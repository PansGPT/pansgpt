"""Compare existing Groq and Google Chat adapters on bounded synthetic workloads."""

import argparse
import asyncio
import io
import json
import sys
import time
from pathlib import Path

import structlog.testing
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "apps/api"))
from app.core.config import settings  # noqa: E402
from app.core.diagnostics import error_fields  # noqa: E402
from app.engines.provider_adapters import google_turn, groq_turn  # noqa: E402
from app.engines.provider_capacity import close_capacity, redis_client  # noqa: E402
from app.engines.thinking import ThinkingStreamParser  # noqa: E402
from app.engines.vision import vision_engine  # noqa: E402


def teaching_image() -> bytes:
    image = Image.new("RGB", (512, 192), "white")
    ImageDraw.Draw(image).multiline_text(
        (28, 24),
        "Time (h)      Concentration (mg/L)\n\n0             8\n4             4\n8             2",
        fill="black",
        spacing=10,
        font_size=20,
    )
    output = io.BytesIO()
    image.save(output, format="PNG")
    return output.getvalue()


async def evaluate(
    output: Path, pause: float, cases: list[str] | None, gemma_secondary: bool
) -> None:
    fixtures = json.loads(
        (ROOT / "apps/api/tests/fixtures/stabilization-chat.json").read_text(encoding="utf-8")
    )
    chosen = (
        [case for case in fixtures if case["id"] in cases]
        if cases
        else [case for case in fixtures if case.get("compare") or case.get("vision")]
    )
    if cases and {case["id"] for case in chosen} != set(cases):
        raise ValueError("Unknown evaluation case")
    if any(case["id"] == "image-graph" for case in chosen):
        raise ValueError("Use the image-to-graph API fixture to exercise tool orchestration")
    output.parent.mkdir(parents=True, exist_ok=True)

    # Keep the application's eligibility and quota accounting with a smaller output grant.
    settings.TEXT_CHAT_MAX_TOKENS = min(settings.TEXT_CHAT_MAX_TOKENS, 768)
    settings.VISION_REPLY_MAX_TOKENS = min(settings.VISION_REPLY_MAX_TOKENS, 256)
    if not settings.AI_CAPACITY_ENABLED or not settings.redis_connection_url:
        raise RuntimeError("Configured capacity admission is required")
    results = []
    try:
        started = time.monotonic()
        try:
            async with asyncio.timeout(4):
                await redis_client().ping()
            print(json.dumps({"redis_prewarm_ms": round((time.monotonic() - started) * 1000)}))
        except Exception as exc:
            print(json.dumps({"redis_prewarm_failure": error_fields(exc)}))
        for case in chosen:
            vision = bool(case.get("vision"))
            for provider, key, model, adapter in (
                (
                    "groq",
                    settings.GROQ_API_KEY,
                    settings.GROQ_VISION_MODEL if vision else settings.GROQ_FALLBACK_MODEL,
                    groq_turn,
                ),
                (
                    "google",
                    settings.GEMINI_API_KEY,
                    settings.GEMINI_SECONDARY_MODEL
                    if gemma_secondary
                    else settings.GEMINI_PRIMARY_MODEL,
                    google_turn,
                ),
            ):
                if vision and provider != "groq":
                    continue
                record = {"case": case["id"], "provider": provider, "model": model}
                if not key or not settings.provider_privacy_allowed(provider):
                    results.append({**record, "outcome": "ineligible"})
                    continue
                if results:
                    await asyncio.sleep(pause)
                system = "You are a concise pharmacy tutor. Distinguish evidence from inference."
                if case.get("evidence"):
                    system += (
                        "\nUse only this note and give its page when citing.\n" + case["evidence"]
                    )
                messages = [
                    {"role": "system", "content": system},
                    *case.get("history", []),
                    {"role": "user", "content": case["message"]},
                ]
                parser = ThinkingStreamParser()
                answer = ""
                first_output = None
                started = time.monotonic()
                with structlog.testing.capture_logs() as logs:
                    try:
                        async with asyncio.timeout(25):
                            if vision:
                                answer = await vision_engine._call_groq_vision(
                                    teaching_image(), "image/png", case["message"], system
                                )
                            else:
                                from contextlib import aclosing

                                _, stream = await adapter(key, model, messages, None)
                                async with aclosing(stream):
                                    async for chunk in stream:
                                        visible, _ = parser.feed(chunk)
                                        if visible.strip() and first_output is None:
                                            first_output = time.monotonic() - started
                                        answer += visible
                                tail, _ = parser.flush()
                                answer += tail
                        outcome = "complete" if answer.strip() else "empty"
                    except Exception as exc:
                        outcome = "failed"
                        record["failure"] = error_fields(exc)
                elapsed = time.monotonic() - started
                record.update(
                    outcome=outcome,
                    total_ms=round(elapsed * 1000),
                    first_useful_ms=round(first_output * 1000)
                    if first_output is not None
                    else round(elapsed * 1000)
                    if answer.strip()
                    else None,
                    answer=answer.strip() or None,
                    review=case["review"],
                    usage=[
                        {
                            name: entry[name]
                            for name in (
                                "reserved_tokens",
                                "actual_tokens",
                                "prompt_tokens",
                                "completion_tokens",
                                "thinking_tokens",
                                "elapsed_ms",
                            )
                            if entry.get(name) is not None
                        }
                        for entry in logs
                        if entry.get("event") == "provider_request_budget"
                    ],
                )
                results.append(record)
                print(json.dumps(record), flush=True)
    finally:
        await close_capacity()
        output.write_text(
            json.dumps(results, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--live", action="store_true")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--pause", type=float, default=10)
    parser.add_argument("--case", action="append")
    parser.add_argument("--gemma-secondary", action="store_true")
    args = parser.parse_args()
    if not args.live or not 0 <= args.pause <= 60 or len(args.case or []) > 4:
        parser.error("Require --live, a pause of 0–60 seconds, and at most four selected cases")
    asyncio.run(evaluate(args.output, args.pause, args.case, args.gemma_secondary))
