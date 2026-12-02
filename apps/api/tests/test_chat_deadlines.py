import asyncio  # [CHAT FIX]
import time  # [CHAT FIX]
from collections.abc import AsyncIterator  # [CHAT FIX]
from unittest.mock import AsyncMock, MagicMock  # [CHAT FIX]

import pytest  # [CHAT FIX]
from fastapi.testclient import TestClient  # [CHAT FIX]

from app.core.config import settings  # [CHAT FIX]
from app.engines import query_expansion, reranker  # [CHAT FIX]
from app.engines.llm import MultiTierLlmEngine  # [CHAT FIX]
from app.main import app  # [CHAT FIX]
from tests.conftest import TenantTestState  # [CHAT FIX]


@pytest.fixture  # [CHAT FIX]
def bounded_engine(monkeypatch: pytest.MonkeyPatch) -> MultiTierLlmEngine:  # [CHAT FIX]
    for name, value in {  # [CHAT FIX]
        "CHAT_FIRST_CHUNK_TIMEOUT_S": 0.02,  # [CHAT FIX]
        "CHAT_CHUNK_GAP_TIMEOUT_S": 0.02,  # [CHAT FIX]
        "CHAT_TOTAL_TIMEOUT_S": 0.15,  # [CHAT FIX]
        "HYDE_TIMEOUT_S": 0.02,  # [CHAT FIX]
    }.items():  # [CHAT FIX]
        monkeypatch.setitem(settings.__dict__, name, value)  # [CHAT FIX]
    engine = MultiTierLlmEngine()  # [CHAT FIX]
    engine.gemini_key = "live-fixture"  # [CHAT FIX]
    engine.groq_key = "live-fixture"  # [CHAT FIX]
    engine.openrouter_key = "live-fixture"  # [CHAT FIX]
    monkeypatch.setattr(engine, "_record_telemetry", AsyncMock())  # [CHAT FIX]
    monkeypatch.setattr(  # [CHAT FIX]
        engine,  # [CHAT FIX]
        "_call_groq_turn",  # [CHAT FIX]
        AsyncMock(side_effect=RuntimeError("mock unavailable")),  # [CHAT FIX]
    )  # [CHAT FIX]
    monkeypatch.setattr(  # [CHAT FIX]
        engine,  # [CHAT FIX]
        "_call_openrouter",  # [CHAT FIX]
        AsyncMock(side_effect=RuntimeError("mock unavailable")),  # [CHAT FIX]
    )  # [CHAT FIX]
    return engine  # [CHAT FIX]


async def collect(engine: MultiTierLlmEngine) -> list[tuple[str, object, str]]:  # [CHAT FIX]
    return [  # [CHAT FIX]
        event  # [CHAT FIX]
        async for event in engine.stream_agentic_chat(  # [CHAT FIX]
            "Academic tutor",  # [CHAT FIX]
            "Offline question",  # [CHAT FIX]
            enable_tools=False,  # [CHAT FIX]
        )  # [CHAT FIX]
    ]  # [CHAT FIX]


async def normal_stream() -> AsyncIterator[str]:  # [CHAT FIX]
    yield "Clean "  # [CHAT FIX]
    yield "answer."  # [CHAT FIX]


async def test_private_packets_cannot_spend_the_fallback_familys_budget(
    bounded_engine, monkeypatch
):
    monkeypatch.setattr(settings, "CHAT_CHUNK_GAP_TIMEOUT_S", 1.0)
    bounded_engine.openrouter_key = None
    closed = asyncio.Event()

    async def private_stream():
        try:
            yield "<think>Private activity</think>"
            await asyncio.Event().wait()
        finally:
            closed.set()

    groq = AsyncMock(return_value=([], private_stream()))
    google = AsyncMock(return_value=([], normal_stream()))
    monkeypatch.setattr(bounded_engine, "_call_groq_turn", groq)
    monkeypatch.setattr(bounded_engine, "_call_gemma_turn", google)
    events = [
        event
        async for event in bounded_engine.stream_agentic_chat(
            "Tutor",
            "Synthetic",
            enable_tools=False,
            deadline=asyncio.get_running_loop().time() + 0.35,
        )
    ]
    assert closed.is_set()
    groq.assert_awaited_once()
    google.assert_awaited_once()
    visible = [(data["token"], provider) for kind, data, provider in events if kind == "text_chunk"]
    assert "".join(text for text, _ in visible) == "Clean answer."
    assert all(provider == "google" for _, provider in visible)


@pytest.mark.parametrize("stage", ["creation", "lazy_first", "chunk_gap"])  # [CHAT FIX]
async def test_stalled_model_falls_back_without_partial_text(  # [CHAT FIX]
    bounded_engine: MultiTierLlmEngine,  # [CHAT FIX]
    monkeypatch: pytest.MonkeyPatch,  # [CHAT FIX]
    stage: str,  # [CHAT FIX]
) -> None:  # [CHAT FIX]
    closed = asyncio.Event()  # [CHAT FIX]

    async def stalled() -> AsyncIterator[str]:  # [CHAT FIX]
        try:  # [CHAT FIX]
            if stage == "chunk_gap":  # [CHAT FIX]
                yield "GARBLED PARTIAL"  # [CHAT FIX]
            await asyncio.Event().wait()  # [CHAT FIX]
            yield "unreachable"  # [CHAT FIX]
        finally:  # [CHAT FIX]
            closed.set()  # [CHAT FIX]

    async def turn(  # [CHAT FIX]
        model: str,  # [CHAT FIX]
        *args: object,  # [CHAT FIX]
    ) -> tuple[list[object], AsyncIterator[str]]:  # [CHAT FIX]
        if model == bounded_engine.primary_model:  # [CHAT FIX]
            if stage == "creation":  # [CHAT FIX]
                await asyncio.Event().wait()  # [CHAT FIX]
            return [], stalled()  # [CHAT FIX]
        return [], normal_stream()  # [CHAT FIX]

    call = AsyncMock(side_effect=turn)  # [CHAT FIX]
    monkeypatch.setattr(bounded_engine, "_call_gemma_turn", call)  # [CHAT FIX]
    events = await asyncio.wait_for(collect(bounded_engine), timeout=0.5)  # [CHAT FIX]
    text = "".join(  # [CHAT FIX]
        payload["token"]  # [CHAT FIX]
        for kind, payload, _ in events  # [CHAT FIX]
        if kind == "text_chunk"  # [CHAT FIX]
    )  # [CHAT FIX]
    if stage == "chunk_gap":  # [CHAT FIX 2]
        # Once streaming has started, the new contract requires an error, without fallback.  # [CHAT FIX 2]
        assert text == "GARBLED PARTIAL"  # [CHAT FIX 2]
        assert call.await_count == 1  # [CHAT FIX 2]
        errors = [payload for kind, payload, _ in events if kind == "error"]  # [CHAT FIX 2]
        assert len(errors) == 1  # [CHAT FIX 2]
        assert errors[0]["code"] == "TIMEOUT" and errors[0]["retryable"] is True  # [CHAT FIX 2]
        assert closed.is_set()  # [CHAT FIX 2]
        return  # [CHAT FIX 2]
    assert text == "Clean answer."  # [CHAT FIX]
    assert "GARBLED" not in text  # [CHAT FIX]
    assert call.await_count == 2  # [CHAT FIX]
    assert call.await_args_list[1].args[0] == bounded_engine.secondary_model  # [CHAT FIX]
    if stage != "creation":  # [CHAT FIX]
        assert closed.is_set()  # [CHAT FIX]


async def test_every_model_hangs_returns_error_within_total_deadline(  # [CHAT FIX]
    bounded_engine: MultiTierLlmEngine,  # [CHAT FIX]
    monkeypatch: pytest.MonkeyPatch,  # [CHAT FIX]
) -> None:  # [CHAT FIX]
    monkeypatch.setitem(settings.__dict__, "CHAT_FIRST_CHUNK_TIMEOUT_S", 0.04)  # [CHAT FIX]
    monkeypatch.setitem(settings.__dict__, "CHAT_TOTAL_TIMEOUT_S", 0.06)  # [CHAT FIX]

    async def hang(*args: object) -> None:  # [CHAT FIX]
        await asyncio.Event().wait()  # [CHAT FIX]

    monkeypatch.setattr(  # [CHAT FIX]
        bounded_engine,  # [CHAT FIX]
        "_call_gemma_turn",  # [CHAT FIX]
        AsyncMock(side_effect=hang),  # [CHAT FIX]
    )  # [CHAT FIX]
    monkeypatch.setattr(  # [CHAT FIX]
        bounded_engine,  # [CHAT FIX]
        "_call_groq_turn",  # [CHAT FIX]
        AsyncMock(side_effect=hang),  # [CHAT FIX]
    )  # [CHAT FIX]
    monkeypatch.setattr(  # [CHAT FIX]
        bounded_engine,  # [CHAT FIX]
        "_call_openrouter",  # [CHAT FIX]
        AsyncMock(side_effect=hang),  # [CHAT FIX]
    )  # [CHAT FIX]
    started = time.monotonic()  # [CHAT FIX]
    events = await asyncio.wait_for(collect(bounded_engine), timeout=0.5)  # [CHAT FIX]
    assert time.monotonic() - started < 0.2  # [CHAT FIX]
    errors = [payload for kind, payload, _ in events if kind == "error"]  # [CHAT FIX]
    assert len(errors) == 1  # [CHAT FIX]
    assert errors[0]["error"]  # [CHAT FIX]
    assert not any(kind == "text_chunk" for kind, _, _ in events)  # [CHAT FIX]


async def test_normal_model_preserves_answer(  # [CHAT FIX]
    bounded_engine: MultiTierLlmEngine,  # [CHAT FIX]
    monkeypatch: pytest.MonkeyPatch,  # [CHAT FIX]
) -> None:  # [CHAT FIX]
    call = AsyncMock(side_effect=lambda *args: ([], normal_stream()))  # [CHAT FIX]
    monkeypatch.setattr(bounded_engine, "_call_gemma_turn", call)  # [CHAT FIX]
    events = await collect(bounded_engine)  # [CHAT FIX]
    assert (  # [CHAT FIX]
        "".join(  # [CHAT FIX]
            payload["token"]  # [CHAT FIX]
            for kind, payload, _ in events  # [CHAT FIX]
            if kind == "text_chunk"  # [CHAT FIX]
        )  # [CHAT FIX]
        == "Clean answer."  # [CHAT FIX]
    )  # [CHAT FIX]
    assert all(provider == "google" for _, _, provider in events)  # [CHAT FIX]
    assert call.await_count == 1  # [CHAT FIX]


async def test_chat_generator_closes_from_another_task(  # [CHAT FIX]
    bounded_engine: MultiTierLlmEngine,  # [CHAT FIX]
    monkeypatch: pytest.MonkeyPatch,  # [CHAT FIX]
) -> None:  # [CHAT FIX]
    monkeypatch.setattr(  # [CHAT FIX]
        bounded_engine,  # [CHAT FIX]
        "_call_gemma_turn",  # [CHAT FIX]
        AsyncMock(side_effect=lambda *args: ([], normal_stream())),  # [CHAT FIX]
    )  # [CHAT FIX]
    stream = bounded_engine.stream_agentic_chat(  # [CHAT FIX]
        "Tutor",  # [CHAT FIX]
        "Offline",  # [CHAT FIX]
        enable_tools=False,  # [CHAT FIX]
    )  # [CHAT FIX]
    await anext(stream)  # [CHAT FIX]
    await asyncio.create_task(stream.aclose())  # [CHAT FIX]


async def test_hyde_outer_deadline_bounds_a_hanging_client(  # [CHAT FIX]
    bounded_engine: MultiTierLlmEngine,  # [CHAT FIX]
    monkeypatch: pytest.MonkeyPatch,  # [CHAT FIX]
) -> None:  # [CHAT FIX]
    engine = query_expansion.QueryExpansionEngine()  # [CHAT FIX]

    async def hang(*args: object) -> None:  # [CHAT FIX]
        await asyncio.Event().wait()  # [CHAT FIX]

    monkeypatch.setattr(engine, "_call_hyde_generation", hang)  # [CHAT FIX]
    log = MagicMock()  # [CHAT FIX]
    monkeypatch.setattr(query_expansion, "logger", log)  # [CHAT FIX]
    started = time.monotonic()  # [CHAT FIX]
    passage = await asyncio.wait_for(  # [CHAT FIX]
        engine.generate_hyde_passage("Offline clinical question"),  # [CHAT FIX]
        timeout=0.3,  # [CHAT FIX]
    )  # [CHAT FIX]
    assert time.monotonic() - started < 0.15  # [CHAT FIX]
    assert passage == engine.generate_heuristic_hyde("Offline clinical question")  # [CHAT FIX]
    failure = next(  # [CHAT FIX]
        call  # [CHAT FIX]
        for call in log.warning.call_args_list  # [CHAT FIX]
        if call.args[0] == "hyde_generation_failed"  # [CHAT FIX]
    )  # [CHAT FIX]
    assert failure.kwargs["error_type"] == "TimeoutError"  # [CHAT FIX]
    assert failure.kwargs["error_location"]
    assert "error" not in failure.kwargs and "query" not in failure.kwargs


async def test_failed_live_models_return_error_instead_of_offline_text(  # [CHAT FIX]
    bounded_engine: MultiTierLlmEngine,  # [CHAT FIX]
    monkeypatch: pytest.MonkeyPatch,  # [CHAT FIX]
) -> None:  # [CHAT FIX]
    monkeypatch.setattr(  # [CHAT FIX]
        bounded_engine,  # [CHAT FIX]
        "_call_gemma_turn",  # [CHAT FIX]
        AsyncMock(side_effect=RuntimeError("mock unavailable")),  # [CHAT FIX]
    )  # [CHAT FIX]
    events = await collect(bounded_engine)  # [CHAT FIX]
    assert [kind for kind, _, _ in events] == ["error"]  # [CHAT FIX]
    assert events[0][1]["error"]  # [CHAT FIX]


def test_chat_route_bounds_hanging_retrieval(  # [CHAT FIX]
    tenant_state: TenantTestState,  # [CHAT FIX]
    monkeypatch: pytest.MonkeyPatch,  # [CHAT FIX]
) -> None:  # [CHAT FIX]
    timeout_at = asyncio.timeout_at
    timeouts: dict[asyncio.Task[object], list[tuple[float, asyncio.Timeout]]] = {}

    def observe_timeout(deadline: float | None) -> asyncio.Timeout:
        timeout = timeout_at(deadline)
        if (task := asyncio.current_task()) is not None and deadline is not None:
            timeouts.setdefault(task, []).append((deadline, timeout))
        return timeout

    monkeypatch.setattr(asyncio, "timeout_at", observe_timeout)

    async def hang(*args: object, **kwargs: object) -> None:
        task = asyncio.current_task()
        assert task is not None
        # Expire the real request timeout only after retrieval starts. This
        # isolates it from the earlier preparation and retrieval deadlines.
        _, request_timeout = max(timeouts[task], key=lambda item: item[0])
        request_timeout.reschedule(asyncio.get_running_loop().time())
        await asyncio.Event().wait()

    tenant_state.retrieval.side_effect = hang  # [CHAT FIX]
    response = TestClient(app).post(  # [CHAT FIX]
        "/api/v1/ai/chat/sessions/018f3a30-0001-7000-8000-000000000001/stream",  # [CHAT FIX]
        json={"message": "Offline question"},  # [CHAT FIX]
    )  # [CHAT FIX]
    assert response.status_code == 200  # [CHAT FIX]
    assert "event: error" in response.text  # [CHAT FIX]
    assert "The answer timed out." in response.text  # [CHAT FIX]
    assert "event: done" in response.text  # Semantic inference starts before retrieval.
    assert '"code": "TIMEOUT"' in response.text
    tenant_state.retrieval.assert_awaited_once()


def test_chat_route_forwards_model_error(tenant_state: TenantTestState) -> None:  # [CHAT FIX]
    async def failed(  # [CHAT FIX]
        **kwargs: object,  # [CHAT FIX]
    ) -> AsyncIterator[tuple[str, dict[str, str], str]]:  # [CHAT FIX]
        yield "error", {"error": "Clear model failure."}, "error"  # [CHAT FIX]

    tenant_state.ai.side_effect = failed  # [CHAT FIX]
    response = TestClient(app).post(  # [CHAT FIX]
        "/api/v1/ai/chat/sessions/018f3a30-0001-7000-8000-000000000001/stream",  # [CHAT FIX]
        json={"message": "Offline question"},  # [CHAT FIX]
    )  # [CHAT FIX]
    assert "event: error" in response.text  # [CHAT FIX]
    assert "Clear model failure." in response.text  # [CHAT FIX]
    assert "event: done" not in response.text  # [CHAT FIX]


async def test_reranker_timeout_logs_exception_details(  # [CHAT FIX]
    monkeypatch: pytest.MonkeyPatch,  # [CHAT FIX]
) -> None:  # [CHAT FIX]
    engine = reranker.CandidateReranker()  # [CHAT FIX]
    monkeypatch.setattr(settings, "COHERE_API_KEY", None)  # [CHAT FIX]
    monkeypatch.setattr(settings, "RERANKER_PROVIDER", "flashrank")  # [CHAT FIX]
    monkeypatch.setattr(settings, "RERANKER_TIMEOUT_SECONDS", 0.01)  # [CHAT FIX]

    async def hang(*args: object) -> None:  # [CHAT FIX]
        await asyncio.Event().wait()  # [CHAT FIX]

    monkeypatch.setattr(engine, "_rerank_with_flashrank", hang)  # [CHAT FIX]
    log = MagicMock()  # [CHAT FIX]
    monkeypatch.setattr(reranker, "logger", log)  # [CHAT FIX]
    await engine.rerank(  # [CHAT FIX]
        "query",  # [CHAT FIX]
        [{"content": "query", "dense_score": 1.0}],  # [CHAT FIX]
    )  # [CHAT FIX]
    failure = log.warning.call_args  # [CHAT FIX]
    assert failure.args[0] == "reranker_timeout_fallback_engaged"  # [CHAT FIX]
    assert failure.kwargs["error_type"] == "TimeoutError"  # [CHAT FIX]
    assert failure.kwargs["error_location"]
    assert "error" not in failure.kwargs and "query" not in failure.kwargs
