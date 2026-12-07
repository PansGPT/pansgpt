"""Real semantic routing boundary with synthetic provider output and tenant storage."""

import asyncio
import json
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from httpx import AsyncClient

from app.core.config import settings
from app.engines import intent_classifier as routing
from app.engines import provider_capacity, routing_provider
from app.engines.intent_classifier import IntentClassifier
from app.routers import chat
from tests.conftest import TenantTestState
from tests.test_intent_classifier import decision


def semantic_router(monkeypatch: pytest.MonkeyPatch, output: str) -> AsyncMock:
    monkeypatch.setitem(settings.__dict__, "GROQ_API_KEY", "fixture")
    monkeypatch.setitem(settings.__dict__, "GROQ_ZDR_CONFIRMED", True)
    completion = AsyncMock(return_value=output)
    monkeypatch.setattr(routing, "routing_completion", completion)
    monkeypatch.setattr(chat.llm_engine, "_record_telemetry", AsyncMock())
    engine = IntentClassifier()
    monkeypatch.setattr(chat.intent_classifier, "classify", engine.classify)
    return completion


async def test_quota_check_timeout_reports_retryable_error_without_dispatch_or_charge(
    client: AsyncClient, tenant_state: TenantTestState, monkeypatch: pytest.MonkeyPatch
) -> None:
    semantic_router(monkeypatch, "unused")
    monkeypatch.setattr(routing, "routing_completion", routing_provider.routing_completion)
    monkeypatch.setattr(settings, "AI_CAPACITY_ENABLED", True)
    monkeypatch.setattr(provider_capacity, "ADMISSION_ATTEMPT_TIMEOUT_S", 0.02)
    monkeypatch.setattr(provider_capacity, "ADMISSION_TIMEOUT_S", 0.5)

    async def stalled_quota_check(*args: object) -> None:
        await asyncio.Event().wait()

    quota = AsyncMock(side_effect=stalled_quota_check)
    monkeypatch.setattr(provider_capacity, "redis_client", lambda: SimpleNamespace(eval=quota))
    provider = AsyncMock()
    monkeypatch.setattr(routing_provider, "_routing_completion", provider)
    finish = AsyncMock()
    monkeypatch.setattr(chat, "_finish_chat_credit", finish)
    response = await client.post(
        "/api/v1/ai/chat/sessions/018f3a30-0001-7000-8000-000000000001/stream",
        json={"message": "Check the reported market close", "enable_tools": True},
    )

    assert response.status_code == 200
    assert '"code": "AI_QUOTA_CHECK_UNAVAILABLE"' in response.text
    assert "Usage checks are temporarily unavailable. Try again in a moment." in response.text
    error = json.loads(response.text.split("event: error\ndata: ", 1)[1].splitlines()[0])
    done = json.loads(response.text.split("event: done\ndata: ", 1)[1].splitlines()[0])
    assert error["retryable"] is True and done["full_text"] == ""
    assert quota.await_count == 2 and quota.await_args_list[0] == quota.await_args_list[1]
    provider.assert_not_awaited()
    tenant_state.ai.assert_not_called()
    tenant_state.retrieval.assert_not_awaited()
    finish.assert_awaited_once()
    assert finish.call_args.kwargs["refund"] is True


async def test_routing_failover_uses_thinking_recovery_and_saves_one_exchange(
    client: AsyncClient,
    tenant_state: TenantTestState,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from app.engines.routing_provider import RoutingTransportError

    completion = semantic_router(monkeypatch, "unused")
    completion.side_effect = [
        RoutingTransportError("connection.start_tls.started", "ConnectTimeout"),
        decision(answer="I'm PansGPT, your study assistant."),
    ]
    response = await client.post(
        "/api/v1/ai/chat/sessions/018f3a30-0001-7000-8000-000000000001/stream",
        json={"message": "But aren't you PansGPT?"},
    )
    assert "event: recovery" in response.text and "event: error" not in response.text
    assert response.text.index("event: recovery") < response.text.index("event: text_chunk")
    assert "I'm PansGPT" in response.text
    assert [call.args[0] for call in completion.call_args_list] == ["groq", "google"]
    writes = tenant_state.connection.execute.await_args_list
    assert sum("INSERT INTO public.chat_messages" in call.args[0] for call in writes) == 2
    tenant_state.ai.assert_not_called()
    tenant_state.retrieval.assert_not_awaited()


@pytest.mark.parametrize("bound", [False, True])
async def test_intent_decider_can_answer_without_material_search_even_in_a_pdf_chat(
    client: AsyncClient, tenant_state: TenantTestState, monkeypatch: pytest.MonkeyPatch, bound: bool
) -> None:
    session_id = next(iter(tenant_state.sessions))
    if bound:
        tenant_state.sessions[session_id]["document_id"] = next(iter(tenant_state.documents))
    completion = semantic_router(
        monkeypatch, decision(answer="Here is a general explanation of the concept.")
    )
    response = await client.post(
        f"/api/v1/ai/chat/sessions/{session_id}/stream",
        json={"message": "Explain this concept generally"},
    )
    assert "Here is a general explanation" in response.text and "event: done" in response.text
    assert "not found in your course materials" not in response.text
    completion.assert_awaited_once()
    assert json.loads(completion.call_args.args[4])["available_context"]["document"] is bound
    tenant_state.retrieval.assert_not_awaited()
    tenant_state.ai.assert_not_called()


async def test_simple_reply_is_one_completion_no_retrieval_or_second_generation(
    client: AsyncClient, tenant_state: TenantTestState, monkeypatch: pytest.MonkeyPatch
) -> None:
    completion = semantic_router(
        monkeypatch, decision(answer="<think>PRIVATE PLAN</think>Hello! Ready to study?")
    )
    finish = AsyncMock()
    monkeypatch.setattr(chat, "_finish_chat_credit", finish)
    response = await client.post(
        "/api/v1/ai/chat/sessions/018f3a30-0001-7000-8000-000000000001/stream",
        json={"message": "hello chat"},
    )
    assert response.status_code == 200
    assert "Hello! Ready to study?" in response.text
    assert "PRIVATE" not in response.text and "greeting_conversational" not in response.text
    assert "event: done" in response.text
    completion.assert_awaited_once()
    chat.llm_engine._record_telemetry.assert_awaited_once()
    telemetry = chat.llm_engine._record_telemetry.call_args.args
    assert telemetry[0] == "groq" and telemetry[3] > 0 and telemetry[4] > 0
    tenant_state.retrieval.assert_not_awaited()
    tenant_state.ai.assert_not_called()
    chat._auto_generate_session_title.assert_not_awaited()
    finish.assert_awaited_once()
    assert finish.call_args.kwargs["refund"] is False
    saves = [
        c.args
        for c in tenant_state.connection.execute.await_args_list
        if "INSERT INTO public.chat_messages" in c.args[0] and "'assistant'" in c.args[0]
    ]
    assert saves and saves[-1][4] == "Hello! Ready to study?"


async def test_clinical_handoff_discards_speculative_answer_and_uses_retrieval(
    client: AsyncClient, tenant_state: TenantTestState, monkeypatch: pytest.MonkeyPatch
) -> None:
    completion = semantic_router(
        monkeypatch,
        decision(
            intent="clinical_reasoning",
            clinical_risk=True,
            answer="UNVERIFIED CLINICAL ADVICE",
            retrieval_query="Medicine safety during pregnancy",
        ),
    )
    response = await client.post(
        "/api/v1/ai/chat/sessions/018f3a30-0001-7000-8000-000000000001/stream",
        json={"message": "Can I take it while pregnant?"},
    )
    assert response.status_code == 200 and "UNVERIFIED" not in response.text
    assert "Scoped test answer." in response.text
    completion.assert_awaited_once()
    tenant_state.retrieval.assert_awaited_once()
    assert tenant_state.retrieval.call_args.kwargs["query"] == "Medicine safety during pregnancy"
    assert tenant_state.ai.call_args.kwargs["fast_path"] is False


async def test_essay_emits_model_status_before_streamed_generation_without_retrieval(
    client: AsyncClient, tenant_state: TenantTestState, monkeypatch: pytest.MonkeyPatch
) -> None:
    completion = semantic_router(
        monkeypatch,
        decision(
            action="grounded",
            response_mode="extended",
            intent="general_assistance",
            answer="",
            public_progress=[
                {"code": "writing_response", "label": "Connecting surfactants to household uses"}
            ],
        ),
    )
    response = await client.post(
        "/api/v1/ai/chat/sessions/018f3a30-0001-7000-8000-000000000001/stream",
        json={
            "message": "write an essay on the benefits of surfactants in the household management"
        },
    )
    assert response.status_code == 200
    assert "Connecting surfactants to household uses" in response.text
    assert response.text.index("event: public_progress") < response.text.index("event: text_chunk")
    assert "Scoped test answer." in response.text and "event: done" in response.text
    tenant_state.retrieval.assert_not_awaited()
    tenant_state.ai.assert_called_once()
    assert tenant_state.ai.call_args.kwargs["enable_tools"] is False
    completion.assert_awaited_once()


async def test_follow_up_tool_request_can_use_history_without_forcing_a_new_search(
    client: AsyncClient, tenant_state: TenantTestState, monkeypatch: pytest.MonkeyPatch
) -> None:
    completion = semantic_router(
        monkeypatch,
        decision(action="grounded", intent="skill_generation", requires_tools=True, answer=""),
    )
    response = await client.post(
        "/api/v1/ai/chat/sessions/018f3a30-0001-7000-8000-000000000001/stream",
        json={"message": "Turn that into a presentation"},
    )
    assert response.status_code == 200
    tenant_state.retrieval.assert_not_awaited()
    assert tenant_state.ai.call_args.kwargs["enable_tools"] is True
    assert "event: artifact_ready" in response.text
    sent = json.loads(completion.call_args.args[4])
    assert "recent_conversation" in sent


async def test_routing_outage_finishes_with_retry_error_refund_and_no_retrieval(
    client: AsyncClient,
    tenant_state: TenantTestState,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    completion = semantic_router(monkeypatch, "unused")
    completion.side_effect = TimeoutError("synthetic provider outage")
    finish = AsyncMock()
    monkeypatch.setattr(chat, "_finish_chat_credit", finish)
    response = await client.post(
        "/api/v1/ai/chat/sessions/018f3a30-0001-7000-8000-000000000001/stream",
        json={"message": "hello"},
    )
    assert response.status_code == 200
    assert "query_classified" not in capsys.readouterr().out
    assert '"code": "AI_ROUTING_UNAVAILABLE"' in response.text
    assert '"retryable": true' in response.text and "event: done" in response.text
    assert "not found in your course materials" not in response.text
    tenant_state.retrieval.assert_not_awaited()
    tenant_state.ai.assert_not_called()
    finish.assert_awaited_once()
    assert finish.call_args.kwargs["refund"] is True
    assert not [
        c
        for c in tenant_state.connection.execute.await_args_list
        if "INSERT INTO public.chat_messages" in c.args[0] and "'assistant'" in c.args[0]
    ]


@pytest.mark.parametrize("failure", ["timeout", "unavailable"])
async def test_retrieval_failure_is_retryable_not_false_source_absence(
    client: AsyncClient,
    tenant_state: TenantTestState,
    monkeypatch: pytest.MonkeyPatch,
    failure: str,
) -> None:
    import asyncio

    monkeypatch.setitem(settings.__dict__, "CHAT_RETRIEVAL_TIMEOUT_S", 0.02)
    if failure == "timeout":

        async def hang(**kwargs: object) -> None:
            await asyncio.Event().wait()

        tenant_state.retrieval.side_effect = hang
    else:
        tenant_state.retrieval.side_effect = RuntimeError("synthetic database outage")
    finish = AsyncMock()
    monkeypatch.setattr(chat, "_finish_chat_credit", finish)
    response = await asyncio.wait_for(
        client.post(
            "/api/v1/ai/chat/sessions/018f3a30-0001-7000-8000-000000000001/stream",
            json={"message": "Explain this clinical topic"},
        ),
        timeout=1,
    )
    assert (
        "RETRIEVAL_TIMEOUT" in response.text
        if failure == "timeout"
        else "RETRIEVAL_UNAVAILABLE" in response.text
    )
    assert '"retryable": true' in response.text and "event: done" in response.text
    assert "not found in your course materials" not in response.text
    tenant_state.ai.assert_not_called()
    assert finish.call_args.kwargs["refund"] is True
