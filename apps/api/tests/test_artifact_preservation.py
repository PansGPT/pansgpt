"""Completed artifacts survive a later failure without replay or false success."""

import asyncio
import io
import json
import uuid
from collections.abc import AsyncGenerator
from unittest.mock import AsyncMock, MagicMock

import pytest
from fastapi import BackgroundTasks, Request
from httpx import AsyncClient
from PIL import Image, ImageDraw

from app.core.config import settings
from app.engines import chat_images, skill_registry
from app.engines.chat_interactions import ChatTurn
from app.engines.chat_runs import chat_runs
from app.engines.llm import MultiTierLlmEngine
from app.engines.skills import SKILL_TOOL_DEFINITIONS
from app.engines.vision import VisionAnalysisEngine
from app.models.chat import ArtifactReadyPayload, StreamChatRequest
from app.routers import chat
from tests.conftest import TenantTestState
from tests.test_chat_images import fake_storage, image_record

SESSION = "018f3a30-0001-7000-8000-000000000001"


def graph() -> ArtifactReadyPayload:
    return ArtifactReadyPayload(
        skill_name="plot_graph",
        title="Synthetic graph",
        mime_type="application/json",
        file_extension="json",
        content={
            "type": "line",
            "title": "Synthetic graph",
            "data": {"labels": ["A", "B"], "datasets": [{"label": "Series", "data": [1, 2]}]},
        },
    )


@pytest.fixture
def recorded_chat(
    tenant_state: TenantTestState, monkeypatch: pytest.MonkeyPatch
) -> tuple[dict[str, dict[str, object]], AsyncMock]:
    rows: dict[str, dict[str, object]] = {}
    original_fetch = tenant_state.connection.fetch.side_effect

    async def write(sql: str, *args: object) -> str:
        if "INSERT INTO public.chat_messages" in sql:
            assistant = "'assistant'" in sql
            rows[str(args[0])] = {
                "id": args[0],
                "session_id": args[1],
                "parent_message_id": args[2],
                "role": "assistant" if assistant else "user",
                "content": args[3],
                "citations": args[4] if assistant else None,
                "thinking_text": args[5] if assistant else None,
                "tool_calls": args[6] if assistant else None,
                "image_metadata": None if assistant else args[4],
                "created_at": "2026-11-20T00:00:00Z",
                "is_active_branch": True,
                "branch_index": 0,
            }
        return "INSERT 0 1"

    async def fetch(sql: str, *args: object) -> list[dict[str, object]]:
        if "FROM public.chat_messages" in sql and "WHERE session_id = $1" in sql:
            return list(rows.values())
        return await original_fetch(sql, *args)

    tenant_state.connection.execute.side_effect = write
    tenant_state.connection.fetch.side_effect = fetch
    settle = AsyncMock()
    monkeypatch.setattr(chat, "_finish_chat_credit", settle)
    return rows, settle


@pytest.mark.parametrize("failure", ["provider", "timeout", "exception"])
async def test_saved_graph_survives_later_failure_and_history_reload(
    client: AsyncClient,
    tenant_state: TenantTestState,
    recorded_chat: tuple[dict[str, dict[str, object]], AsyncMock],
    monkeypatch: pytest.MonkeyPatch,
    failure: str,
) -> None:
    rows, settle = recorded_chat
    if failure == "timeout":
        monkeypatch.setattr(settings, "CHAT_TOTAL_TIMEOUT_S", 0.15)

    async def inference(**kwargs: object) -> AsyncGenerator[tuple[str, object, str], None]:
        yield "tool_start", {"call_id": "graph", "tool_name": "plot_graph"}, "mock"
        yield "artifact_ready", graph(), "mock"
        # Resuming the engine proves the API already committed the checkpoint.
        saved = next(row for row in rows.values() if row["role"] == "assistant")
        assert json.loads(str(saved["tool_calls"]))["artifacts"][0]["title"] == "Synthetic graph"
        if failure == "timeout":
            await asyncio.Event().wait()
        if failure == "exception":
            raise RuntimeError("Synthetic private follow-up failure")
        yield "error", {"code": "PROVIDER_ERROR", "retryable": True}, "mock"

    tenant_state.ai.side_effect = inference
    response = await client.post(
        f"/api/v1/ai/chat/sessions/{SESSION}/stream", json={"message": "Plot a synthetic graph"}
    )
    assert response.status_code == 200
    assert "event: artifact_ready" in response.text
    assert "event: error" not in response.text
    assert '"completion_warning": "additional_work_incomplete"' in response.text
    assert "Synthetic private" not in response.text
    settle.assert_awaited_once()
    assert settle.call_args.kwargs["refund"] is False
    snapshot = (await client.get(f"/api/v1/ai/chat/sessions/{SESSION}/run")).json()
    assert snapshot["status"] == "complete"
    assert snapshot["completion_warning"] == "additional_work_incomplete"
    assert snapshot["retry_blocked"] is True
    history = (await client.get(f"/api/v1/ai/chat/sessions/{SESSION}")).json()
    assistant = next(item for item in history["messages"] if item["role"] == "assistant")
    assert assistant["extra_parts"]["artifacts"][0]["title"] == "Synthetic graph"
    assert assistant["completion_warning"] == "additional_work_incomplete"
    assert len([row for row in rows.values() if row["role"] == "assistant"]) == 1
    assert tenant_state.ai.call_count == 1


async def test_final_save_updates_checkpoint_and_clears_its_warning(
    client: AsyncClient,
    tenant_state: TenantTestState,
    recorded_chat: tuple[dict[str, dict[str, object]], AsyncMock],
) -> None:
    rows, settle = recorded_chat

    async def inference(**kwargs: object) -> AsyncGenerator[tuple[str, object, str], None]:
        yield "artifact_ready", graph(), "mock"
        yield "text_chunk", {"token": "Your graph is ready."}, "mock"

    tenant_state.ai.side_effect = inference
    response = await client.post(
        f"/api/v1/ai/chat/sessions/{SESSION}/stream", json={"message": "Plot a synthetic graph"}
    )
    assert "event: error" not in response.text
    saved = [row for row in rows.values() if row["role"] == "assistant"]
    assert len(saved) == 1 and saved[0]["content"] == "Your graph is ready."
    assert json.loads(str(saved[0]["tool_calls"]))["completion_warning"] is None
    settle.assert_awaited_once()
    assert settle.call_args.kwargs["refund"] is False


async def test_in_band_tool_failure_preserves_graph_and_records_partial_completion(
    client: AsyncClient,
    tenant_state: TenantTestState,
    recorded_chat,
) -> None:
    rows, settle = recorded_chat

    async def inference(**kwargs: object) -> AsyncGenerator[tuple[str, object, str], None]:
        yield "artifact_ready", graph(), "mock"
        yield "tool_start", {"call_id": "other", "tool_name": "generate_flashcards"}, "mock"
        yield (
            "tool_end",
            {"call_id": "other", "tool_name": "generate_flashcards", "status": "error"},
            "mock",
        )
        yield "text_chunk", {"token": "Your graph is ready."}, "mock"

    tenant_state.ai.side_effect = inference
    response = await client.post(
        f"/api/v1/ai/chat/sessions/{SESSION}/stream",
        json={"message": "Make a graph and flashcards"},
    )
    assert "event: error" not in response.text and "event: artifact_ready" in response.text
    assert '"completion_warning": "additional_work_incomplete"' in response.text
    saved = next(row for row in rows.values() if row["role"] == "assistant")
    assert (
        json.loads(str(saved["tool_calls"]))["completion_warning"] == "additional_work_incomplete"
    )
    settle.assert_awaited_once()
    assert settle.call_args.kwargs["refund"] is False


async def test_image_to_graph_uses_one_generation_and_the_saved_graph_reloads(
    client: AsyncClient,
    tenant_state: TenantTestState,
    recorded_chat,
    monkeypatch,
) -> None:
    session, attachment = image_record(tenant_state)
    image = Image.new("RGB", (512, 192), "white")
    ImageDraw.Draw(image).multiline_text(
        (28, 24), "Time (h)   Concentration (mg/L)\n0   8\n4   4\n8   2", fill="black"
    )
    raw = io.BytesIO()
    image.save(raw, format="PNG")
    pixels = raw.getvalue()
    attachment["byte_size"] = len(pixels)
    fake_storage(monkeypatch, attachment)
    monkeypatch.setattr(
        chat_images.storage_engine, "download_bytes", AsyncMock(return_value=pixels)
    )

    question = "Plot the teaching image and explain the half-life."
    turn = ChatTurn(
        str(uuid.uuid4()),
        str(uuid.uuid4()),
        str(uuid.uuid4()),
        None,
        question,
        [],
        [attachment],
        False,
    )
    monkeypatch.setattr(chat, "prepare_turn", AsyncMock(return_value=turn))
    monkeypatch.setattr(chat, "release_turn", AsyncMock())
    vision = VisionAnalysisEngine()
    vision.groq_key = "fixture-live-key"
    observe_image = AsyncMock(
        return_value="Visible table: 0 h = 8 mg/L; 4 h = 4 mg/L; 8 h = 2 mg/L."
    )
    monkeypatch.setattr(vision, "_call_groq_vision", observe_image)
    monkeypatch.setattr(chat_images, "vision_engine", vision)

    engine = MultiTierLlmEngine()
    engine.groq_key, engine.openrouter_key, engine.gemini_key = "fixture-live-key", None, None
    monkeypatch.setattr(engine, "_record_telemetry", AsyncMock())
    monkeypatch.setattr(
        skill_registry, "available_tools", AsyncMock(return_value=SKILL_TOOL_DEFINITIONS)
    )
    monkeypatch.setattr(chat.llm_engine, "stream_agentic_chat", engine.stream_agentic_chat)
    generate = AsyncMock(
        return_value=(
            [
                {
                    "id": "fixture-graph",
                    "name": "plot_graph",
                    "arguments": {
                        "graph_type": "line",
                        "title": "Concentration over time",
                        "data": {
                            "labels": ["0", "4", "8"],
                            "datasets": [{"label": "Concentration", "data": [8, 4, 2]}],
                            "x_label": "Time (h)",
                            "y_label": "Concentration (mg/L)",
                        },
                        "_completion_summary": "The half-life is 4 hours because the concentration halves every 4 hours.",
                    },
                }
            ],
            None,
        )
    )
    monkeypatch.setattr(engine, "_call_groq_turn", generate)

    response = await client.post(
        f"/api/v1/ai/chat/sessions/{session}/stream",
        json={
            "message": question,
            "attachment_ids": [attachment["id"]],
            "action_mode": "plot_graph",
        },
    )
    assert response.status_code == 200 and "event: error" not in response.text
    assert response.text.count("event: artifact_ready") == 1
    assert "half-life is 4 hours" in response.text
    observe_image.assert_awaited_once()
    with Image.open(io.BytesIO(observe_image.call_args.args[0])) as received:
        assert received.size == (512, 192)
    assert observe_image.call_args.args[2] == question
    assert observe_image.call_args.kwargs["max_output_tokens"] == 640
    assert "8 mg/L" in generate.call_args.args[0][0]["content"]
    offered = {tool["function"]["name"] for tool in generate.call_args.args[1]}
    assert offered - {"rag_search", "web_search"} == {"plot_graph"}

    history = (await client.get(f"/api/v1/ai/chat/sessions/{session}")).json()
    assistant = next(item for item in history["messages"] if item["role"] == "assistant")
    chart = assistant["extra_parts"]["artifacts"][0]["content"]["data"]
    assert chart["datasets"][0]["data"] == [8, 4, 2]
    assert chart["x_label"] == "Time (h)" and chart["y_label"] == "Concentration (mg/L)"
    generate.assert_awaited_once()


async def test_unsaved_artifact_is_never_announced_ready(
    client: AsyncClient, tenant_state: TenantTestState, monkeypatch: pytest.MonkeyPatch
) -> None:
    async def reject_checkpoint(sql: str, *args: object) -> str:
        if "INSERT INTO public.chat_messages" in sql and "'assistant'" in sql:
            raise RuntimeError("Synthetic checkpoint failure")
        return "UPDATE 1"

    async def inference(**kwargs: object) -> AsyncGenerator[tuple[str, object, str], None]:
        yield "artifact_ready", graph(), "mock"

    tenant_state.connection.execute.side_effect = reject_checkpoint
    tenant_state.ai.side_effect = inference
    settle = AsyncMock()
    monkeypatch.setattr(chat, "_finish_chat_credit", settle)
    response = await client.post(
        f"/api/v1/ai/chat/sessions/{SESSION}/stream", json={"message": "Plot a synthetic graph"}
    )
    assert "event: error" in response.text
    assert "event: artifact_ready" not in response.text
    assert "completion_warning" not in response.text
    settle.assert_awaited_once()
    assert settle.call_args.kwargs["refund"] is True


async def test_saved_text_is_successful_even_when_settlement_passes_the_answer_deadline(
    client,
    tenant_state,
    recorded_chat,
    monkeypatch,
):
    rows, settle = recorded_chat
    monkeypatch.setattr(settings, "CHAT_TOTAL_TIMEOUT_S", 0.25)

    async def delayed_settlement(*args, **kwargs):
        assert any(row["role"] == "assistant" for row in rows.values())
        await asyncio.sleep(0.3)

    settle.side_effect = delayed_settlement
    response = await client.post(
        f"/api/v1/ai/chat/sessions/{SESSION}/stream", json={"message": "Synthetic question"}
    )
    assert "event: done" in response.text and "event: error" not in response.text
    settle.assert_awaited_once()
    assert settle.call_args.kwargs["refund"] is False


async def test_later_storage_outage_keeps_the_committed_artifact(
    client: AsyncClient,
    tenant_state: TenantTestState,
    recorded_chat: tuple[dict[str, dict[str, object]], AsyncMock],
) -> None:
    rows, settle = recorded_chat
    write = tenant_state.connection.execute.side_effect
    assistant_writes = 0

    async def outage(sql: str, *args: object) -> str:
        nonlocal assistant_writes
        if "INSERT INTO public.chat_messages" in sql and "'assistant'" in sql:
            assistant_writes += 1
            if assistant_writes > 1:
                raise RuntimeError("Synthetic storage outage after checkpoint")
        return await write(sql, *args)

    async def inference(**kwargs: object) -> AsyncGenerator[tuple[str, object, str], None]:
        yield "artifact_ready", graph(), "mock"
        yield "text_chunk", {"token": "Your graph is ready."}, "mock"

    tenant_state.connection.execute.side_effect = outage
    tenant_state.ai.side_effect = inference
    response = await client.post(
        f"/api/v1/ai/chat/sessions/{SESSION}/stream", json={"message": "Plot a synthetic graph"}
    )
    assert "event: error" not in response.text
    assert '"completion_warning": "additional_work_incomplete"' in response.text
    saved = next(row for row in rows.values() if row["role"] == "assistant")
    parts = json.loads(str(saved["tool_calls"]))
    assert parts["artifacts"][0]["title"] == "Synthetic graph"
    assert parts["completion_warning"] == "additional_work_incomplete"
    settle.assert_awaited_once()
    assert settle.call_args.kwargs["refund"] is False


async def test_stop_after_checkpoint_keeps_material_and_settles_once(
    tenant_state: TenantTestState,
    recorded_chat: tuple[dict[str, dict[str, object]], AsyncMock],
) -> None:
    rows, settle = recorded_chat

    async def inference(**kwargs: object) -> AsyncGenerator[tuple[str, object, str], None]:
        yield "artifact_ready", graph(), "mock"
        await asyncio.Event().wait()

    tenant_state.ai.side_effect = inference
    response = await chat.stream_chat_session(
        MagicMock(spec=Request),
        SESSION,
        StreamChatRequest(message="Synthetic graph"),
        BackgroundTasks(),
        tenant_state.user,
    )
    async for frame in response.body_iterator:
        if frame.startswith("event: artifact_ready"):
            break
    await response.body_iterator.aclose()
    run = chat_runs.get(SESSION, str(tenant_state.user.id), str(tenant_state.user.university_id))
    assert run is not None and run.task is not None and not run.task.done()
    run.task.cancel()
    await run.task
    assert run.snapshot.status == "cancelled"
    assert any(row["role"] == "assistant" for row in rows.values())
    settle.assert_awaited_once()
    assert settle.call_args.kwargs["refund"] is False
