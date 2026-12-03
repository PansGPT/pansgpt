# ==============================================================================
# PansGPT 2.0 Database Connection & Query Helper (Supabase PostgreSQL)
# ==============================================================================

import asyncio
import base64
import random
import ssl
import time
from collections.abc import AsyncGenerator, AsyncIterator
from contextlib import asynccontextmanager
from functools import lru_cache
from typing import Any
from weakref import WeakKeyDictionary

import asyncpg
import structlog

from app.core.config import settings
from app.core.diagnostics import error_fields

logger = structlog.get_logger(__name__)
CONNECT_TIMEOUT_S = 10.0
COMMAND_TIMEOUT_S = 15.0


class DatabaseUnavailable(RuntimeError):
    """The caller could not acquire a database connection."""


_db_pool: asyncpg.Pool | None = None
_recovery_task: asyncio.Task[None] | None = None
_init_locks: WeakKeyDictionary[asyncio.AbstractEventLoop, asyncio.Lock] = WeakKeyDictionary()
_fallback_slots: WeakKeyDictionary[asyncio.AbstractEventLoop, asyncio.Semaphore] = (
    WeakKeyDictionary()
)


@lru_cache(maxsize=1)
def _database_ssl_context(encoded_ca: str) -> ssl.SSLContext:
    pem = base64.b64decode(encoded_ca, validate=True).decode("ascii")
    return ssl.create_default_context(cadata=pem)


async def _connect(*args: Any, **kwargs: Any) -> asyncpg.Connection:
    started = time.monotonic()
    try:
        if settings.DATABASE_CA_PEM_BASE64:
            kwargs["ssl"] = _database_ssl_context(settings.DATABASE_CA_PEM_BASE64)
        return await asyncpg.connect(*args, **kwargs)
    except Exception as exc:
        logger.warning(
            "database_connection_failed",
            phase="postgres_connect",
            elapsed_ms=round((time.monotonic() - started) * 1000),
            **error_fields(exc),
        )
        raise


async def init_db_pool(min_size: int = 1, max_size: int = 10) -> asyncpg.Pool | None:
    """Initializes global asyncpg connection pool with statement_cache_size=0 for Supabase pooler."""
    global _db_pool
    if _db_pool is not None:
        return _db_pool
    if not settings.DATABASE_URL:
        return None
    lock = _init_locks.setdefault(asyncio.get_running_loop(), asyncio.Lock())
    async with lock:
        if _db_pool is not None:
            return _db_pool
        started = time.monotonic()
        try:
            _db_pool = await asyncpg.create_pool(
                settings.DATABASE_URL,
                connect=_connect,
                statement_cache_size=0,
                min_size=min_size,
                max_size=max_size,
                timeout=CONNECT_TIMEOUT_S,
                command_timeout=COMMAND_TIMEOUT_S,
            )
            logger.info(
                "database_connection_pool_initialized",
                min_size=min_size,
                max_size=max_size,
                elapsed_ms=round((time.monotonic() - started) * 1000),
            )
            return _db_pool
        except Exception as exc:
            logger.warning(
                "database_pool_initialization_failed",
                phase="postgres_connect",
                timeout_s=CONNECT_TIMEOUT_S,
                elapsed_ms=round((time.monotonic() - started) * 1000),
                recovery="background_retry",
                **error_fields(exc),
            )
            return None


def start_db_recovery(min_size: int = 1, max_size: int = 10) -> None:
    """One bounded retry loop per worker, rather than a new pool per request."""
    global _recovery_task
    if (
        _db_pool is not None
        or not settings.DATABASE_URL
        or (_recovery_task and not _recovery_task.done())
    ):
        return

    async def recover() -> None:
        attempt = 0
        while _db_pool is None:
            delay = min(30, 2 ** min(attempt, 5)) + random.uniform(0, 0.25)
            logger.info(
                "database_pool_recovery_wait", attempt=attempt + 1, retry_after_s=round(delay, 2)
            )
            await asyncio.sleep(delay)
            if await init_db_pool(min_size=min_size, max_size=max_size) is not None:
                logger.info("database_pool_recovered", attempts=attempt + 1)
                return
            attempt += 1

    _recovery_task = asyncio.create_task(recover(), name="database-pool-recovery")


async def close_db_pool() -> None:
    """Gracefully shuts down global connection pool."""
    global _db_pool, _recovery_task
    if _recovery_task is not None:
        _recovery_task.cancel()
        await asyncio.gather(_recovery_task, return_exceptions=True)
        _recovery_task = None
    if (pool := _db_pool) is not None:
        try:
            async with asyncio.timeout(5):
                await pool.close()
        except TimeoutError:
            # asyncpg terminates outstanding connections when close is cancelled.
            logger.warning("database_connection_pool_close_timed_out")
        finally:
            _db_pool = None


@asynccontextmanager
async def get_db_connection(
    timeout: float = 5.0,
) -> AsyncGenerator[asyncpg.Connection | None, None]:
    """
    Async context manager yielding an active asyncpg connection.
    Uses the bounded pool in API/worker processes and bounded direct connections
    for standalone callers that did not start a pool lifecycle.
    Pool acquisition includes both the caller's wait allowance and a cold-connect
    allowance because asyncpg may perform DNS, TCP, TLS and authentication during checkout.
    CRITICAL: statement_cache_size=0 is required for Supabase pgbouncer / connection pooler.
    """
    if not settings.DATABASE_URL:
        yield None
        return

    # Catch acquisition errors only. Exceptions raised by the caller must propagate.
    if (pool := _db_pool) is not None:
        started = time.monotonic()
        try:
            pooled_conn = await pool.acquire(timeout=timeout + CONNECT_TIMEOUT_S)
        except Exception as exc:
            logger.warning(
                "pooled_connection_acquire_failed",
                **error_fields(exc),
                timeout_s=timeout + CONNECT_TIMEOUT_S,
                elapsed_ms=round((time.monotonic() - started) * 1000),
                pool_open=pool.get_size(),
                pool_idle=pool.get_idle_size(),
                pool_limit=pool.get_max_size(),
            )
            # Opening extra direct connections when the pool is saturated defeats
            # its limit and can exhaust the hosted free-tier connection allowance.
            yield None
            return
        else:
            try:
                yield pooled_conn
            finally:
                await pool.release(pooled_conn)
            return

    if _recovery_task is not None:
        # One process-level reconnect attempt serves all waiting requests.
        yield None
        return

    slots = _fallback_slots.setdefault(asyncio.get_running_loop(), asyncio.Semaphore(3))
    try:
        async with asyncio.timeout(timeout):
            await slots.acquire()
    except TimeoutError as exc:
        logger.warning("database_fallback_saturated", timeout_s=timeout, **error_fields(exc))
        yield None
        return
    if _db_pool is not None or _recovery_task is not None:
        slots.release()
        async with get_db_connection(timeout=timeout) as connection:
            yield connection
        return
    try:
        conn = await _connect(
            settings.DATABASE_URL,
            statement_cache_size=0,
            timeout=max(timeout, CONNECT_TIMEOUT_S),
            command_timeout=COMMAND_TIMEOUT_S,
        )
    except asyncio.CancelledError:
        slots.release()
        raise
    except Exception:
        slots.release()
        yield None
    else:
        try:
            yield conn
        finally:
            try:
                await conn.close(timeout=2)
            except Exception:
                pass
            finally:
                slots.release()


@asynccontextmanager
async def require_db_connection(timeout: float = 5.0) -> AsyncIterator[asyncpg.Connection]:
    async with get_db_connection(timeout=timeout) as conn:
        if conn is None:
            raise DatabaseUnavailable("Database connection is unavailable")
        yield conn


async def fetch_rows(sql: str, *args: Any, timeout: float = 5.0) -> list[asyncpg.Record]:
    """Executes a SELECT query and returns all matching records."""
    async with get_db_connection(timeout=timeout) as conn:
        if not conn:
            return []
        return await conn.fetch(sql, *args)


async def fetch_one(sql: str, *args: Any, timeout: float = 5.0) -> asyncpg.Record | None:
    """Executes a SELECT query and returns a single record or None."""
    async with get_db_connection(timeout=timeout) as conn:
        if not conn:
            return None
        return await conn.fetchrow(sql, *args)


async def execute_command(sql: str, *args: Any, timeout: float = 5.0) -> str | None:
    """Executes an INSERT, UPDATE, or DELETE command."""
    async with get_db_connection(timeout=timeout) as conn:
        if not conn:
            return None
        return await conn.execute(sql, *args)
