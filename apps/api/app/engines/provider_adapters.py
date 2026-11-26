"""Provider-specific transport preserving tool messages, streaming and privacy controls."""

import json
import uuid
from collections.abc import AsyncIterator
from typing import Any

import httpx

from app.core.config import settings
from app.engines.governance_policy import temperature
from app.engines.provider_capacity import generation_token_limit, observe, provider_budget


class IncompleteProviderOutput(RuntimeError):
    code = "OUTPUT_TRUNCATED"


def check_finish_reason(reason: object) -> None:
    if str(reason).upper() in {"LENGTH", "MAX_TOKENS", "FINISHREASON.MAX_TOKENS"}:
        raise IncompleteProviderOutput("The provider reached its output limit")


def finalize_calls(calls: list[dict[str, Any]]) -> None:
    for call in calls:
        call["id"] = call.get("id") or f"call_{uuid.uuid4().hex}"
        arguments = call.get("arguments") or {}
        if isinstance(arguments, str):
            arguments = json.loads(arguments)
        if not isinstance(arguments, dict):
            raise ValueError("Tool arguments must be a JSON object")
        call["arguments"] = arguments


def openai_delta(delta: dict[str, Any], calls: list[dict[str, Any]]) -> str:
    for item in delta.get("tool_calls") or []:
        index = item.get("index", 0)
        while len(calls) <= index:
            calls.append({"id": "", "name": "", "arguments": ""})
        call = calls[index]
        if item.get("id"):
            call["id"] = item["id"]
        function = item.get("function") or {}
        call["name"] += function.get("name") or ""
        call["arguments"] += function.get("arguments") or ""
    thought = delta.get("reasoning") or delta.get("reasoning_content") or ""
    return (f"<think>{thought}</think>" if thought else "") + (delta.get("content") or "")


async def google_turn(
    key: str, model: str, messages: list[dict[str, Any]], tools: list[dict[str, Any]] | None
) -> tuple[list[dict[str, Any]], AsyncIterator[str]]:
    from google import genai
    from google.genai import types

    settings.require_provider_privacy("google")
    contents = []
    system = []
    for message in messages:
        role = message["role"]
        if role == "system":
            system.append(message.get("content") or "")
            continue
        parts = []
        if role == "tool":
            value = message.get("content") or "{}"
            try:
                result = json.loads(value)
            except (ValueError, TypeError):
                result = {"result": value}
            if not isinstance(result, dict):
                result = {"result": result}
            parts.append(
                types.Part.from_function_response(name=message.get("name", "tool"), response=result)
            )
        else:
            if message.get("content"):
                parts.append(types.Part.from_text(text=message["content"]))
            for call in message.get("tool_calls") or []:
                function = call["function"]
                args = function.get("arguments") or "{}"
                parts.append(
                    types.Part(
                        function_call=types.FunctionCall(
                            name=function["name"],
                            args=json.loads(args) if isinstance(args, str) else args,
                        )
                    )
                )
        if parts:
            contents.append(
                types.Content(role="model" if role == "assistant" else "user", parts=parts)
            )
    declarations = [tool["function"] for tool in tools or []]
    config = types.GenerateContentConfig(
        temperature=temperature.get(),
        system_instruction="\n".join(system),
        tools=[types.Tool(function_declarations=declarations)] if declarations else None,
        max_output_tokens=settings.TEXT_CHAT_MAX_TOKENS,
        automatic_function_calling=types.AutomaticFunctionCallingConfig(disable=True),
    )
    # One retry policy owns the budget; do not hide SDK retries inside each
    # outer generation attempt and accidentally multiply free-tier requests.
    client = genai.Client(
        api_key=key,
        http_options=types.HttpOptions(
            retry_options=types.HttpRetryOptions(attempts=1),
        ),
    )
    calls: list[dict[str, Any]] = []

    async def stream() -> AsyncIterator[str]:
        last_thinking = 0
        last_output = 0
        try:
            token_limit = generation_token_limit(
                "google", {"messages": messages, "tools": tools}, settings.TEXT_CHAT_MAX_TOKENS
            )
            async with provider_budget(
                "google",
                model,
                {"messages": messages, "tools": tools},
                token_limit,
                fit_output=True,
            ) as admitted_output:
                config.max_output_tokens = admitted_output
                response = await client.aio.models.generate_content_stream(
                    model=model, contents=contents, config=config
                )
                async for chunk in response:
                    usage = getattr(chunk, "usage_metadata", None)
                    if usage is not None:
                        from app.engines.llm import MultiTierLlmEngine

                        await observe(
                            {},
                            getattr(usage, "prompt_token_count", None),
                            getattr(usage, "candidates_token_count", None),
                            additional_thinking_tokens=getattr(usage, "thoughts_token_count", None),
                        )
                        MultiTierLlmEngine._log_provider_usage("google", model, usage)
                    for candidate in chunk.candidates or []:
                        check_finish_reason(getattr(candidate, "finish_reason", None))
                        for part in (candidate.content.parts if candidate.content else []) or []:
                            if part.function_call:
                                calls.append(
                                    {
                                        "id": getattr(part.function_call, "id", None)
                                        or f"call_{uuid.uuid4().hex}",
                                        "name": part.function_call.name,
                                        "arguments": part.function_call.args or {},
                                    }
                                )
                                yield ""
                            if part.text:
                                yield f"<think>{part.text}</think>" if part.thought else part.text
                    if usage is not None:
                        thinking = getattr(usage, "thoughts_token_count", None)
                        output = getattr(usage, "candidates_token_count", None)
                        advanced = (
                            type(thinking) is int
                            and thinking > last_thinking
                            or type(output) is int
                            and output > last_output
                        )
                        if type(thinking) is int:
                            last_thinking = max(last_thinking, thinking)
                        if type(output) is int:
                            last_output = max(last_output, output)
                        if advanced:
                            # A content-free signal of observed generation,
                            # never a fabricated heartbeat or private reasoning.
                            yield ""
        finally:
            await client.aio.aclose()

    return calls, stream()


async def groq_turn(
    key: str, model: str, messages: list[dict[str, Any]], tools: list[dict[str, Any]] | None
) -> tuple[list[dict[str, Any]], AsyncIterator[str]]:
    from groq import AsyncGroq

    settings.require_provider_privacy("groq")
    client = AsyncGroq(api_key=key, max_retries=0)
    calls: list[dict[str, Any]] = []

    async def stream() -> AsyncIterator[str]:
        try:
            token_limit = generation_token_limit(
                "groq", {"messages": messages, "tools": tools}, settings.TEXT_CHAT_MAX_TOKENS
            )
            async with provider_budget(
                "groq",
                model,
                {"messages": messages, "tools": tools},
                token_limit,
                fit_output=True,
            ) as admitted_output:
                kwargs: dict[str, Any] = {
                    "model": model,
                    "messages": messages,
                    "stream": True,
                    "max_tokens": admitted_output,
                    "temperature": temperature.get(),
                }
                if tools:
                    kwargs.update(tools=tools, tool_choice="auto")
                if model.startswith("qwen/"):
                    kwargs["reasoning_format"] = "hidden"
                response = await client.chat.completions.create(**kwargs)
                async for chunk in response:
                    usage = getattr(chunk, "usage", None) or getattr(
                        getattr(chunk, "x_groq", None), "usage", None
                    )
                    if usage is not None:
                        from app.engines.llm import MultiTierLlmEngine

                        await observe(
                            {},
                            getattr(usage, "prompt_tokens", None),
                            getattr(usage, "completion_tokens", None),
                        )
                        MultiTierLlmEngine._log_provider_usage("groq", model, usage)
                    if chunk.choices:
                        check_finish_reason(getattr(chunk.choices[0], "finish_reason", None))
                        delta = chunk.choices[0].delta.model_dump(exclude_none=True)
                        text = openai_delta(delta, calls)
                        if text:
                            yield text
                        elif delta.get("tool_calls"):
                            yield ""
                finalize_calls(calls)
        finally:
            await client.close()

    return calls, stream()


async def openrouter_turn(
    key: str, model: str, messages: list[dict[str, Any]], tools: list[dict[str, Any]] | None
) -> tuple[list[dict[str, Any]], AsyncIterator[str]]:
    settings.require_provider_privacy("openrouter")
    calls: list[dict[str, Any]] = []
    payload: dict[str, Any] = {
        "model": model,
        "messages": messages,
        "stream": True,
        "max_tokens": settings.TEXT_CHAT_MAX_TOKENS,
        "temperature": temperature.get(),
        "provider": {"zdr": True, "data_collection": "deny"},
    }
    if tools:
        payload.update(tools=tools, tool_choice="auto")

    async def stream() -> AsyncIterator[str]:
        token_limit = generation_token_limit("openrouter", payload, settings.TEXT_CHAT_MAX_TOKENS)
        async with provider_budget(
            "openrouter", model, payload, token_limit, fit_output=True
        ) as admitted_output:
            payload["max_tokens"] = admitted_output
            async with httpx.AsyncClient(timeout=settings.CHAT_CHUNK_GAP_TIMEOUT_S) as client:
                async with client.stream(
                    "POST",
                    "https://openrouter.ai/api/v1/chat/completions",
                    headers={"Authorization": f"Bearer {key}"},
                    json=payload,
                ) as response:
                    await observe(response.headers)
                    response.raise_for_status()
                    async for line in response.aiter_lines():
                        if not line.startswith("data:"):
                            continue
                        body = line[5:].strip()
                        if body == "[DONE]":
                            finalize_calls(calls)
                            return
                        data = json.loads(body)
                        if data.get("usage"):
                            from app.engines.llm import MultiTierLlmEngine

                            MultiTierLlmEngine._log_provider_usage(
                                "openrouter", model, data["usage"]
                            )
                        if data.get("error"):
                            raise RuntimeError("OpenRouter reported a streaming error")
                        if data.get("choices"):
                            check_finish_reason(data["choices"][0].get("finish_reason"))
                            delta = data["choices"][0].get("delta") or {}
                            text = openai_delta(delta, calls)
                            if text:
                                yield text
                            elif delta.get("tool_calls"):
                                yield ""
                    finalize_calls(calls)

    return calls, stream()
