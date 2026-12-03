"""Cold authorization connections and pool pressure must not create retry storms."""

import asyncio
import os
import socket
from contextlib import AsyncExitStack, asynccontextmanager
from unittest.mock import AsyncMock, MagicMock
from urllib.parse import urlsplit
from uuid import uuid4

import asyncpg
import pytest
from fastapi import HTTPException

from app.core import database, dependencies
from app.core.config import settings


async def test_authorization_allows_cold_connection_handshake_without_using_cached_roles(
    monkeypatch,
):
    university = uuid4()
    connection = AsyncMock()
    connection.fetchrow.return_value = {
        "roles": ["student"],
        "university_id": university,
        "first_name": None,
        "last_name": None,
        "current_level": "400",
        "terms_accepted_at": None,
        "deleted_at": None,
    }
    pool = AsyncMock()

    async def acquire(*, timeout):
        # A measured ~3-second TLS/auth handshake does not fit the old total budget.
        if timeout <= 3:
            raise TimeoutError()
        assert timeout <= 15
        return connection

    pool.acquire.side_effect = acquire
    monkeypatch.setattr(database, "_db_pool", pool)
    monkeypatch.setattr(dependencies, "_set_cached_role", AsyncMock())
    roles, role, tenant, *_ = await dependencies._lookup_user_profile(str(uuid4()), {})
    assert roles == ["student"] and role == "student" and tenant == university
    connection.fetchrow.assert_awaited_once()
    pool.release.assert_awaited_once_with(connection)


@pytest.mark.parametrize("failure", [TimeoutError(), OSError("Temporary network failure")])
async def test_exhausted_pool_never_spawns_unbounded_direct_connections(monkeypatch, failure):
    pool = MagicMock(spec=asyncpg.Pool)
    pool.acquire.side_effect = failure
    connect = AsyncMock()
    monkeypatch.setattr(database, "_db_pool", pool)
    monkeypatch.setattr(database.asyncpg, "connect", connect)
    async with database.get_db_connection(timeout=3) as connection:
        assert connection is None
    connect.assert_not_awaited()
    pool.release.assert_not_awaited()


async def test_unpooled_connection_has_bounded_handshake_and_query_timeouts(monkeypatch):
    connection = AsyncMock()
    connect = AsyncMock(return_value=connection)
    monkeypatch.setattr(database, "_db_pool", None)
    monkeypatch.setattr(database.asyncpg, "connect", connect)
    async with database.get_db_connection(timeout=3) as result:
        assert result is connection
    assert connect.await_args.kwargs["timeout"] == 10
    assert connect.await_args.kwargs["command_timeout"] == 15
    connection.close.assert_awaited_once()


async def test_database_connection_uses_portable_ca_and_hostname_verification(monkeypatch):
    context = database.ssl.create_default_context()
    create_context = MagicMock(return_value=context)
    connect = AsyncMock()
    monkeypatch.setattr(settings, "DATABASE_CA_PEM_BASE64", "cHVibGljIGNlcnRpZmljYXRl")
    monkeypatch.setattr(database.ssl, "create_default_context", create_context)
    monkeypatch.setattr(database.asyncpg, "connect", connect)
    database._database_ssl_context.cache_clear()
    try:
        await database._connect("synthetic-dsn")
        await database._connect("synthetic-dsn")
        create_context.assert_called_once_with(cadata="public certificate")
        assert connect.await_args.kwargs["ssl"] is context
        assert context.check_hostname and context.verify_mode == database.ssl.CERT_REQUIRED
    finally:
        database._database_ssl_context.cache_clear()


async def test_failed_library_query_releases_pool_connection(client, tenant_state, monkeypatch):
    connection = AsyncMock()
    monkeypatch.setattr("app.routers.library.require_db_connection", database.require_db_connection)
    connection.fetch.side_effect = asyncpg.ConnectionDoesNotExistError()
    pool = MagicMock(spec=asyncpg.Pool)
    pool.acquire = AsyncMock(return_value=connection)
    monkeypatch.setattr(database, "_db_pool", pool)
    response = await client.get("/api/v1/library/documents")
    assert response.status_code == 503
    pool.release.assert_awaited_once_with(connection)


async def test_chat_history_reports_outage_after_successful_ownership_check(
    client, tenant_state, monkeypatch
):
    @asynccontextmanager
    async def unavailable():
        yield None

    monkeypatch.setattr("app.routers.chat.get_db_connection", unavailable)
    session = next(iter(tenant_state.sessions))
    response = await client.get(f"/api/v1/ai/chat/sessions/{session}")
    assert response.status_code == 503
    assert response.json()["detail"] == "Conversation history could not be loaded. Please retry."


@pytest.fixture
def loopback_database_url() -> str:
    url = os.getenv("STABILIZATION_TEST_DATABASE_URL")
    if not url:
        pytest.skip("Dedicated loopback STABILIZATION_TEST_DATABASE_URL not configured")
    assert urlsplit(url).hostname == "127.0.0.1"
    return url


@pytest.mark.live
async def test_real_postgres_pool_bounds_concurrency_and_returns_cancelled_checkout(
    loopback_database_url, monkeypatch
):
    monkeypatch.setattr(settings, "DATABASE_URL", loopback_database_url)
    for _ in range(2):
        pool = await database.init_db_pool(max_size=3)
        assert pool is not None
        try:

            async def query() -> int:
                async with database.require_db_connection() as conn:
                    return await conn.fetchval("SELECT pg_backend_pid() FROM pg_sleep(0.05)")

            backend_ids = await asyncio.gather(*(query() for _ in range(24)))
            assert 1 < len(set(backend_ids)) <= 3
            assert pool.get_idle_size() == pool.get_size()

            async with AsyncExitStack() as borrowers:
                for _ in range(3):
                    await borrowers.enter_async_context(database.require_db_connection())
                with monkeypatch.context() as deadlines:
                    deadlines.setattr(database, "CONNECT_TIMEOUT_S", 0.01)
                    async with database.get_db_connection(timeout=0.05) as saturated:
                        assert saturated is None
                assert pool.get_size() == 3 and pool.get_idle_size() == 0

            started = asyncio.Event()

            async def slow_query() -> None:
                async with database.require_db_connection() as conn:
                    started.set()
                    await conn.execute("SELECT pg_sleep(10)")

            slow = asyncio.create_task(slow_query())
            await started.wait()
            slow.cancel()
            with pytest.raises(asyncio.CancelledError):
                await slow
            async with asyncio.timeout(3):
                await asyncio.gather(*(query() for _ in range(3)))
            assert pool.get_idle_size() == pool.get_size()
        finally:
            await database.close_db_pool()


@pytest.mark.live
async def test_real_postgres_startup_outage_fails_auth_closed_and_recovers(
    loopback_database_url, monkeypatch
):
    with socket.socket() as unavailable:
        unavailable.bind(("127.0.0.1", 0))
        port = unavailable.getsockname()[1]
        monkeypatch.setattr(settings, "DATABASE_URL", f"postgresql://127.0.0.1:{port}/postgres")
        try:
            assert await database.init_db_pool(max_size=3) is None
            database.start_db_recovery(max_size=3)
            with pytest.raises(HTTPException) as caught:
                await dependencies._lookup_user_profile(str(uuid4()), {}, write=True)
            assert caught.value.status_code == 503

            monkeypatch.setattr(settings, "DATABASE_URL", loopback_database_url)
            assert database._recovery_task is not None
            await asyncio.wait_for(asyncio.shield(database._recovery_task), timeout=4)
            assert database._db_pool is not None and database._db_pool.get_max_size() == 3
            row = await database.fetch_one("SELECT 1 AS ready")
            assert row is not None and row["ready"] == 1
        finally:
            await database.close_db_pool()
