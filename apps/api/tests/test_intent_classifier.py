"""Semantic routing contracts, provider failover and backend authority (offline)."""

import asyncio
import json
from unittest.mock import AsyncMock, MagicMock

import pytest

from app.core.config import settings
from app.engines import intent_classifier as routing
from app.engines.intent_classifier import IntentClassifier
from app.models.chat import RouteType, SemanticDecision


def decision(**changes: object) -> str:
    result: dict[str, object] = {
        "action": "answer",
        "intent": "greeting_conversational",
        "evidence_source": "none",
        "requires_tools": False,
        "clinical_risk": False,
        "search_scope": "general",
        "current_information": False,
        "public_search_query": False,
        "confidence": 0.98,
        "answer": "Hello! What would you like to work on?",
        "retrieval_query": None,
        "presentation": None,
        "public_progress": [],
        "response_mode": "brief",
    }
    result.update(changes)
    if "requires_rag" in result:
        result["evidence_source"] = "course" if result.pop("requires_rag") else "none"
    return json.dumps(result)


def test_strict_provider_schema_requires_all_fields_with_legacy_parsing_defaults() -> None:
    schema = SemanticDecision.model_json_schema()
    assert set(schema["required"]) == set(schema["properties"])
    assert schema["additionalProperties"] is False
    parsed = SemanticDecision.model_validate_json(decision())
    assert not parsed.clock_only and not parsed.uses_request_date


@pytest.fixture
def router(monkeypatch: pytest.MonkeyPatch) -> tuple[IntentClassifier, AsyncMock]:
    for field, value in {
        "GROQ_API_KEY": "fixture",
        "GEMINI_API_KEY": "fixture",
        "OPENROUTER_API_KEY": "fixture",
        "GROQ_ZDR_CONFIRMED": True,
        "OPENROUTER_ZDR_CONFIRMED": True,
        "GROQ_FALLBACK_MODEL": "groq-primary",
        "GROQ_SECONDARY_MODEL": "groq-secondary",
        "GEMINI_PRIMARY_MODEL": "google-primary",
        "GEMINI_SECONDARY_MODEL": "google-secondary",
        "OPENROUTER_FAST_MODEL": "router-fast:free",
        "OPENROUTER_FALLBACK_MODEL": "router:free",
    }.items():
        monkeypatch.setitem(settings.__dict__, field, value)
    completion = AsyncMock(return_value=decision())
    monkeypatch.setattr(routing, "routing_completion", completion)
    return IntentClassifier(), completion


@pytest.mark.parametrize(
    "query",
    [
        "hello chat",
        "PansGPT, you awake?",
        "I'm overwhelmed, help me plan my evening.",
        "Could you reword the paragraph you just wrote?",
        "How\u2019s everything going?",
        "Explain bioavailability like I'm new to pharmacy.",
        "\u00bfMe ayudas a organizar mi estudio?",
    ],
)
async def test_arbitrary_simple_wording_uses_model_answer_without_a_phrase_catalog(
    router: tuple[IntentClassifier, AsyncMock], query: str
) -> None:
    engine, completion = router
    result = await engine.classify(query)
    assert result.route == RouteType.FAST_PATH
    assert not result.requires_rag and not result.requires_tools
    assert result.direct_answer == "Hello! What would you like to work on?"
    assert result.routing_provider == "groq" and result.routing_source == "model"
    assert completion.await_count == 1
    assert json.loads(completion.call_args.args[4])["current_message"] == query


async def test_shared_admission_outage_stops_fallbacks_without_poisoning_circuits(
    router: tuple[IntentClassifier, AsyncMock],
) -> None:
    from app.engines.provider_capacity import CapacityDeferred

    engine, completion = router
    completion.side_effect = CapacityDeferred(30, "capacity_store_unavailable")
    result = await engine.classify("Synthetic greeting")
    assert result.routing_source == "fallback"
    assert not result.requires_rag and not result.requires_tools
    assert completion.await_count == 1
    assert engine.circuits.available("groq-primary")


async def test_routing_revisits_only_the_model_whose_capacity_returns(router, monkeypatch):
    from app.engines.provider_capacity import CapacityDeferred

    engine, completion = router
    monkeypatch.setattr(settings, "GEMINI_API_KEY", "")
    monkeypatch.setattr(settings, "OPENROUTER_API_KEY", "")
    completion.side_effect = [
        CapacityDeferred(1, "provider_capacity"),
        CapacityDeferred(45, "provider_rate_limit"),
        decision(),
    ]
    result = await engine.classify(
        "Can we get started?", request_deadline=asyncio.get_running_loop().time() + 5
    )
    assert result.routing_model == "groq-primary" and result.direct_answer
    assert [call.args[1] for call in completion.await_args_list] == [
        "groq-primary",
        "groq-secondary",
        "groq-primary",
    ]


async def test_routing_does_not_wait_for_an_unavailable_provider_to_leave_cooldown(router):
    from app.engines.provider_capacity import CapacityDeferred

    engine, completion = router
    completion.side_effect = [
        CapacityDeferred(18, "provider_capacity"),
        CapacityDeferred(20, "provider_capacity"),
        CapacityDeferred(7, "provider_unavailable"),
        CapacityDeferred(8, "provider_unavailable"),
        CapacityDeferred(45, "provider_rate_limit"),
        CapacityDeferred(45, "provider_rate_limit"),
    ]
    result = await engine.classify(
        "Which service first posted the picture?",
        source_observations="A cropped chart with no visible platform name.",
        request_deadline=asyncio.get_running_loop().time() + 10,
    )
    assert result.routing_source == "fallback"
    assert completion.await_count == 6


async def test_unverified_groq_is_logged_before_google_fallback(router, monkeypatch):
    engine, completion = router
    monkeypatch.setattr(settings, "GROQ_ZDR_CONFIRMED", False)
    logger = MagicMock()
    monkeypatch.setattr(routing, "logger", logger)
    result = await engine.classify("Hello")
    assert result.routing_provider == "google"
    assert completion.await_count == 1
    assert completion.await_args.args[:2] == ("google", "google-primary")
    logger.info.assert_any_call(
        "intent_provider_skipped",
        provider="groq",
        model="groq-primary",
        reason="privacy_not_confirmed",
    )


async def test_actual_router_usage_is_used_for_the_reused_answer(router):
    engine, completion = router

    async def report(*args, **kwargs):
        kwargs["on_usage"](1024, 76)
        return decision()

    completion.side_effect = report
    result = await engine.classify("Hello")
    assert result.direct_answer
    assert result.routing_usage_source == "reported"
    assert (result.routing_prompt_tokens, result.routing_completion_tokens) == (1024, 76)


async def test_current_public_evidence_can_be_combined_with_requested_course_material(router):
    engine, completion = router
    completion.return_value = decision(
        action="grounded",
        intent="general_assistance",
        evidence_source="course_and_web",
        current_information=True,
        public_search_query=True,
        retrieval_query="Current public hand-hygiene guidance",
        answer="",
    )
    result = await engine.classify("Compare the course protocol with today's guidance.")
    assert result.requires_rag and result.requires_web
    assert result.direct_answer is None


async def test_long_selected_history_is_declared_without_sending_hidden_branches(
    router: tuple[IntentClassifier, AsyncMock],
) -> None:
    engine, completion = router
    history = [
        {
            "role": "user" if i % 2 == 0 else "assistant",
            "content": f"Synthetic selected message {i}",
        }
        for i in range(12)
    ]
    await engine.classify("What did we agree to do first?", history=history)
    context = json.loads(completion.call_args.args[4])
    assert context["earlier_selected_history_available"] is True
    assert len(context["recent_conversation"]) <= 8


async def test_short_clinical_request_cannot_bypass_grounding_with_conflicting_answer(
    router: tuple[IntentClassifier, AsyncMock],
) -> None:
    engine, completion = router
    completion.return_value = decision(
        intent="clinical_reasoning", clinical_risk=True, answer="UNVERIFIED ADVICE"
    )
    result = await engine.classify("Is this medicine safe in pregnancy?")
    assert result.route == RouteType.COMPLEX_PATH and result.requires_rag
    assert result.direct_answer is None


@pytest.mark.parametrize("action", ["grounded", "answer"])
async def test_extended_writing_streams_without_forcing_evidence_or_tools(
    router: tuple[IntentClassifier, AsyncMock], action: str
) -> None:
    engine, completion = router
    completion.return_value = decision(
        action=action,
        intent="general_assistance",
        response_mode="extended",
        answer="",
        public_progress=[{"code": "writing_response", "label": "Organising your essay"}],
    )
    result = await engine.classify(
        "write an essay on the benefits of surfactants in the household management"
    )
    assert result.route == RouteType.COMPLEX_PATH
    assert result.response_mode == "extended" and result.direct_answer is None
    assert result.intent.value == "general_assistance"
    assert not result.requires_rag and not result.requires_tools and not result.requires_web
    assert result.public_progress[0].label == "Organising your essay"
    completion.assert_awaited_once()


@pytest.mark.parametrize("answer", ["word " * 121, "x" * 1201])
async def test_oversized_direct_output_is_handed_off_without_speculative_retrieval(
    router: tuple[IntentClassifier, AsyncMock], answer: str
) -> None:
    engine, completion = router
    completion.return_value = decision(intent="general_assistance", answer=answer)
    result = await engine.classify("Help me write this")
    assert result.route == RouteType.COMPLEX_PATH and result.response_mode == "extended"
    assert result.direct_answer is None
    assert not result.requires_rag and not result.requires_tools and not result.requires_web
    completion.assert_awaited_once()


async def test_extended_deliverable_can_still_need_a_brief_clarifying_question(
    router: tuple[IntentClassifier, AsyncMock],
) -> None:
    engine, completion = router
    completion.return_value = decision(
        action="clarify", intent="general_assistance", answer="What topic should it cover?"
    )
    result = await engine.classify("Write a detailed essay about that")
    assert result.route == RouteType.FAST_PATH and result.response_mode == "brief"
    assert result.direct_answer == "What topic should it cover?"


async def test_model_resolves_follow_up_from_selected_history(
    router: tuple[IntentClassifier, AsyncMock],
) -> None:
    engine, completion = router
    completion.return_value = decision(
        action="grounded",
        intent="skill_generation",
        requires_tools=True,
        requires_rag=True,
        answer="",
        retrieval_query="Create a presentation about renal clearance",
        presentation={"slide_count": 5},
    )
    history = [
        {"role": "user", "content": "Explain renal clearance"},
        {
            "role": "assistant",
            "content": "Renal clearance describes...",
            "thinking_text": "PRIVATE",
        },
        {"role": "system", "content": "PRIVATE SYSTEM"},
    ]
    result = await engine.classify("Turn that into slides", history=history)
    sent = completion.call_args.args[4]
    assert "renal clearance" in sent and "PRIVATE" not in sent
    assert result.requires_tools and result.requires_rag and result.direct_answer is None
    assert result.retrieval_query == "Create a presentation about renal clearance"
    assert result.presentation and result.presentation.slide_count == 5


@pytest.mark.parametrize(
    "context",
    [{"document_id": "synthetic-document"}, {"course_code": "PCL301"}, {"has_attachments": True}],
)
async def test_open_material_does_not_force_greetings_or_general_questions_into_retrieval(
    router: tuple[IntentClassifier, AsyncMock], context: dict[str, object]
) -> None:
    engine, completion = router
    result = await engine.classify("Hello", **context)
    assert result.routing_source == "model"
    assert not result.requires_rag and not result.requires_tools and result.direct_answer
    completion.assert_awaited_once()
    sent = json.loads(completion.call_args.args[4])
    assert sent["available_context"] == {
        "document": bool(context.get("document_id")),
        "course": bool(context.get("course_code")),
        "attachments": bool(context.get("has_attachments")),
        "private_web_blocked": False,
    }


async def test_user_tool_and_retrieval_disables_remain_authoritative(
    router: tuple[IntentClassifier, AsyncMock],
) -> None:
    engine, completion = router
    completion.return_value = decision(
        action="grounded",
        intent="skill_generation",
        requires_rag=True,
        requires_tools=True,
        answer="",
    )
    result = await engine.classify("Make a file", user_enable_rag=False, user_enable_tools=False)
    assert result.route == RouteType.COMPLEX_PATH
    assert not result.requires_rag and not result.requires_tools
    assert result.direct_answer is None


async def test_low_confidence_routes_conservatively_and_ambiguity_can_ask_clarification(
    router: tuple[IntentClassifier, AsyncMock],
) -> None:
    engine, completion = router
    completion.return_value = decision(confidence=0.4)
    result = await engine.classify("That one please")
    assert not result.requires_rag and result.direct_answer is None
    assert result.routing_source == "model" and result.route == RouteType.COMPLEX_PATH
    assert result.intent.value == "uncertain"
    completion.assert_awaited_once()
    completion.return_value = decision(
        action="clarify", intent="uncertain", answer="Which topic do you mean?"
    )
    result = await engine.classify("That one please")
    assert result.direct_answer == "Which topic do you mean?" and not result.requires_rag


@pytest.mark.parametrize(
    "bad",
    [
        "not JSON",
        '{"action":"answer"}',
        decision(answer=""),
        decision(confidence="1"),
        decision(clinical_risk="false"),
        decision(provider="evil"),
    ],
)
async def test_malformed_or_unusable_decisions_never_surface_as_answers(
    router: tuple[IntentClassifier, AsyncMock], bad: str
) -> None:
    engine, completion = router
    completion.return_value = bad
    result = await engine.classify("Any student request")
    assert result.direct_answer is None and not result.requires_rag


async def test_all_provider_families_can_route_with_fallback(
    router: tuple[IntentClassifier, AsyncMock],
) -> None:
    engine, completion = router
    completion.side_effect = [RuntimeError("429"), RuntimeError("429"), decision()]
    result = await engine.classify("Good to see you")
    assert result.routing_provider == "google"
    assert [c.args[0] for c in completion.call_args_list] == ["groq", "groq", "google"]
    completion.reset_mock()
    completion.side_effect = [RuntimeError("offline")] * 4 + [decision()]
    result = await IntentClassifier().classify("Good to see you")
    assert result.routing_provider == "openrouter"
    assert [c.args[0] for c in completion.call_args_list] == [
        "groq",
        "groq",
        "google",
        "google",
        "openrouter",
    ]


async def test_privacy_blocked_providers_receive_no_dispatch(
    router: tuple[IntentClassifier, AsyncMock], monkeypatch: pytest.MonkeyPatch
) -> None:
    engine, completion = router
    monkeypatch.setitem(settings.__dict__, "GROQ_ZDR_CONFIRMED", False)
    monkeypatch.setitem(settings.__dict__, "OPENROUTER_ZDR_CONFIRMED", False)
    result = await engine.classify("Good evening")
    assert result.routing_provider == "google"
    assert completion.call_args.args[0] == "google"


async def test_unavailable_models_return_retryable_failure_without_speculative_retrieval(
    router: tuple[IntentClassifier, AsyncMock],
) -> None:
    engine, completion = router
    completion.side_effect = RuntimeError("unavailable")
    result = await engine.classify("Unrecognized text")
    assert (
        result.routing_source == "fallback"
        and not result.requires_rag
        and not result.requires_tools
    )
    assert result.direct_answer is None


async def test_routing_deadline_is_bounded_and_cancellation_propagates(
    router: tuple[IntentClassifier, AsyncMock], monkeypatch: pytest.MonkeyPatch
) -> None:
    engine, completion = router
    monkeypatch.setitem(settings.__dict__, "INTENT_ROUTER_TOTAL_TIMEOUT_S", 0.035)
    monkeypatch.setitem(settings.__dict__, "INTENT_ROUTER_ATTEMPT_TIMEOUT_S", 0.015)

    async def hang(*args: object, **kwargs: object) -> None:
        await asyncio.Event().wait()

    completion.side_effect = hang
    result = await asyncio.wait_for(engine.classify("Student request"), timeout=0.3)
    assert result.routing_source == "fallback"
    task = asyncio.create_task(engine.classify("Cancel request"))
    await asyncio.sleep(0)
    task.cancel()
    with pytest.raises(asyncio.CancelledError):
        await task


async def test_private_provider_reasoning_and_history_budget(
    router: tuple[IntentClassifier, AsyncMock],
) -> None:
    engine, completion = router
    completion.return_value = "<think>PRIVATE PLAN</think>" + decision()
    history = [{"role": "user", "content": "x" * 5000}] * 20
    result = await engine.classify("Hey", history=history)
    assert result.direct_answer and "PRIVATE" not in result.direct_answer
    sent = json.loads(completion.call_args.args[4])["recent_conversation"]
    assert sum(len(item["content"]) for item in sent) <= 6000


async def test_connection_failure_skips_other_models_and_cools_down_provider(
    router: tuple[IntentClassifier, AsyncMock],
) -> None:
    from app.engines.routing_provider import RoutingTransportError

    engine, completion = router
    completion.side_effect = [
        RoutingTransportError("connection.connect_tcp.started", "ConnectTimeout"),
        decision(),
        decision(),
    ]
    assert (await engine.classify("Hello")).routing_provider == "google"
    assert (await engine.classify("Hello again")).routing_provider == "google"
    assert [call.args[0] for call in completion.call_args_list] == ["groq", "google", "google"]


@pytest.mark.parametrize("openrouter_allowed", [False, True])
async def test_slow_provider_families_cannot_starve_the_next_eligible_fallback(
    router: tuple[IntentClassifier, AsyncMock],
    monkeypatch: pytest.MonkeyPatch,
    openrouter_allowed: bool,
) -> None:
    engine, completion = router
    monkeypatch.setattr(settings, "INTENT_ROUTER_TOTAL_TIMEOUT_S", 0.3)
    monkeypatch.setattr(settings, "INTENT_ROUTER_ATTEMPT_TIMEOUT_S", 0.2)
    monkeypatch.setattr(settings, "OPENROUTER_ZDR_CONFIRMED", openrouter_allowed)
    recovery = MagicMock()

    async def fallback(provider: str, *args: object, **kwargs: object) -> str:
        if provider == ("openrouter" if openrouter_allowed else "google"):
            return decision(answer="Synthetic recovered response")
        await asyncio.Event().wait()
        return "unreachable"

    completion.side_effect = fallback
    result = await asyncio.wait_for(engine.classify("Hello", on_retry=recovery), timeout=0.6)
    assert result.direct_answer == "Synthetic recovered response"
    assert [call.args[0] for call in completion.call_args_list] == (
        ["groq", "google", "openrouter"] if openrouter_allowed else ["groq", "google"]
    )
    recovery.assert_called()
    assert completion.call_args.kwargs["google_thinking_level"] == "minimal"


async def test_exhausted_models_keep_recovery_events_inside_the_existing_contract(
    router: tuple[IntentClassifier, AsyncMock],
) -> None:
    from app.models.chat import ChatRecoveryEvent

    engine, completion = router
    completion.side_effect = ValueError("Synthetic invalid decision")
    events: list[ChatRecoveryEvent] = []
    result = await engine.classify(
        "A synthetic request",
        on_retry=lambda attempt, delay: events.append(
            ChatRecoveryEvent(attempt=attempt, retry_after_ms=round(delay * 1000))
        ),
    )
    assert result.routing_source == "fallback" and not result.requires_rag
    assert len(events) == 5


@pytest.mark.parametrize("kwargs", [{}, {"general": True}, {"rag_context": "Synthetic source"}])
async def test_router_and_answer_prompts_keep_the_same_public_identity(
    router: tuple[IntentClassifier, AsyncMock],
    kwargs: dict[str, object],
) -> None:
    from app.engines.guard import ASSISTANT_IDENTITY, policy_guard

    engine, completion = router
    await engine.classify(
        "What is your name?", history=[{"role": "assistant", "content": "I'm ChatGPT"}]
    )
    assert ASSISTANT_IDENTITY in completion.call_args.args[3]
    assert ASSISTANT_IDENTITY in policy_guard.build_system_prompt(**kwargs)
