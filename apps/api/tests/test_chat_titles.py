"""A first-message title survives unavailable refinement and manual renaming."""

import asyncio
import json
from contextlib import asynccontextmanager
from unittest.mock import AsyncMock, MagicMock

import pytest

from app.engines import chat_titles, routing_provider
from app.engines.provider_capacity import CapacityDeferred

SESSION = "018f3a30-0001-7000-8000-000000000001"
USER = "018f3a30-0001-7000-8000-000000000002"
PROVISIONAL = "Explain synthetic surfactants"
GENERATED = "Synthetic Surfactants Explained"


@pytest.fixture
def title_store(monkeypatch):
    state = {"title": "New Chat", "title_source": "pending"}

    async def execute(query, session, owner, title, *args):
        if "SET title=$3,title_source='generated'" in query:
            eligible = state == {"title": args[0], "title_source": "pending"}
            source = "generated"
        else:
            eligible = state["title_source"] == "pending" and (
                state["title"] == "New Chat" or state["title"] == args[0] != title
            )
            source = "pending"
        if not eligible:
            return "UPDATE 0"
        state.update(title=title, title_source=source)
        return "UPDATE 1"

    conn = MagicMock(execute=AsyncMock(side_effect=execute))

    @asynccontextmanager
    async def database(**kwargs):
        yield conn

    completion = AsyncMock(return_value=json.dumps({"title": GENERATED}))
    monkeypatch.setattr(chat_titles, "get_db_connection", database)

    @asynccontextmanager
    async def admission(*args, **kwargs):
        yield chat_titles.TITLE_OUTPUT_TOKENS

    monkeypatch.setattr(routing_provider, "provider_budget", admission)
    monkeypatch.setattr(routing_provider, "_routing_completion", completion)
    monkeypatch.setattr(chat_titles, "routing_http_client", MagicMock())
    monkeypatch.setitem(chat_titles.settings.__dict__, "GROQ_API_KEY", "synthetic-title-test")
    monkeypatch.setitem(chat_titles.settings.__dict__, "AI_CAPACITY_ENABLED", True)
    monkeypatch.setattr(type(chat_titles.settings), "provider_privacy_allowed", lambda *_: True)
    return state, conn, completion


@pytest.mark.parametrize(
    "question,options,expected",
    [
        ("Good morning chat, how are you doing?", {}, "Greeting"),
        ("Hello!\n\nExplain water diffusion.", {}, "Explain water diffusion"),
        ("explain diffusion", {}, "Explain diffusion"),
        ("", {"attached": True, "image": True}, "Study an attached image"),
        ("See attached", {"attached": True}, "Review a study attachment"),
        (
            "Explain this passage clearly, step by step.\n\nPrivate Reader text",
            {"reader": True},
            "Explain this passage clearly, step by step",
        ),
        (
            "Explain a table from https://example.test/secret student@example.test",
            {},
            "Explain a table from",
        ),
    ],
)
def test_provisional_topic_uses_safe_minimal_context(question, options, expected):
    assert chat_titles.provisional_title(question, **options) == expected


async def test_only_first_concurrent_claim_starts_refinement(title_store):
    state, conn, completion = title_store
    results = await asyncio.gather(
        chat_titles.claim_title(conn, SESSION, USER, PROVISIONAL),
        chat_titles.claim_title(conn, SESSION, USER, "A later question"),
    )
    assert results == [True, False]
    assert state == {"title": PROVISIONAL, "title_source": "pending"}
    await chat_titles.generate_title(SESSION, USER, provisional=PROVISIONAL)
    assert state == {"title": GENERATED, "title_source": "generated"}
    completion.assert_awaited_once()
    assert completion.call_args.args[:2] == ("groq", "openai/gpt-oss-20b")
    assert json.loads(completion.call_args.args[4]) == {"topic": PROVISIONAL}
    assert completion.call_args.kwargs["max_output_tokens"] == 128


async def test_greeting_title_is_replaceable_until_a_study_topic(title_store):
    state, conn, completion = title_store
    assert await chat_titles.claim_title(conn, SESSION, USER, chat_titles.SOCIAL_TITLE)
    assert not await chat_titles.claim_title(conn, SESSION, USER, chat_titles.SOCIAL_TITLE)
    assert state == {"title": "Greeting", "title_source": "pending"}
    assert await chat_titles.claim_title(conn, SESSION, USER, PROVISIONAL)
    assert not await chat_titles.claim_title(conn, SESSION, USER, "Repeat question")
    assert state == {"title": PROVISIONAL, "title_source": "pending"}
    completion.assert_not_awaited()


async def test_manual_rename_during_delayed_refinement_wins(title_store):
    state, conn, completion = title_store
    assert await chat_titles.claim_title(conn, SESSION, USER, PROVISIONAL)

    async def rename(*args, **kwargs):
        state.update(title="My own title", title_source="manual")
        return json.dumps({"title": GENERATED})

    completion.side_effect = rename
    await chat_titles.generate_title(SESSION, USER, provisional=PROVISIONAL)
    assert state == {"title": "My own title", "title_source": "manual"}
    assert not await chat_titles.claim_title(conn, SESSION, USER, "New question")


async def test_valid_title_is_saved_even_if_redis_settlement_outlasts_its_deadline(
    title_store, monkeypatch
):
    state, conn, completion = title_store
    assert await chat_titles.claim_title(conn, SESSION, USER, PROVISIONAL)
    settle_started = asyncio.Event()

    @asynccontextmanager
    async def admission(*args, **kwargs):
        try:
            yield chat_titles.TITLE_OUTPUT_TOKENS
        finally:
            settle_started.set()
            await asyncio.Event().wait()

    monkeypatch.setattr(routing_provider, "provider_budget", admission)
    monkeypatch.setattr(chat_titles, "TITLE_TIMEOUT_S", 0.05)
    await chat_titles.generate_title(SESSION, USER, provisional=PROVISIONAL)
    assert settle_started.is_set()
    assert state == {"title": GENERATED, "title_source": "generated"}
    completion.assert_awaited_once()


@pytest.mark.parametrize("failure", ["redis", "database", "timeout", "empty", "shared_model"])
async def test_unavailable_refinement_leaves_durable_title(title_store, monkeypatch, failure):
    state, conn, completion = title_store
    assert await chat_titles.claim_title(conn, SESSION, USER, PROVISIONAL)
    if failure == "redis":
        completion.side_effect = CapacityDeferred(30, "capacity_store_unavailable")
    if failure == "database":
        conn.execute.side_effect = OSError("synthetic connection failure")
    if failure == "timeout":
        monkeypatch.setattr(chat_titles, "TITLE_TIMEOUT_S", 0.01)

        async def delayed(*args, **kwargs):
            await asyncio.sleep(1)

        completion.side_effect = delayed
    if failure == "empty":
        completion.return_value = '{"title":null}'
    if failure == "shared_model":
        monkeypatch.setitem(
            chat_titles.settings.__dict__, "GROQ_FALLBACK_MODEL", chat_titles.TITLE_MODEL
        )
    await chat_titles.generate_title(SESSION, USER, provisional=PROVISIONAL)
    assert state == {"title": PROVISIONAL, "title_source": "pending"}
    if failure == "shared_model":
        completion.assert_not_awaited()
    else:
        completion.assert_awaited_once()
