import json
import re
from typing import Any

import httpx

from app.core.config import settings


def _parse_json_content(content: Any) -> dict | None:
    if not isinstance(content, str):
        return None
    content = content.strip()
    content = re.sub(r"^```(?:json)?\s*|\s*```$", "", content, flags=re.IGNORECASE)
    try:
        parsed = json.loads(content)
    except (json.JSONDecodeError, TypeError):
        return None
    return parsed if isinstance(parsed, dict) else None


async def _ollama_complete_json(system_prompt: str, user_prompt: str) -> dict | None:
    url = f"{settings.ollama_base_url.rstrip('/')}/api/chat"
    payload = {
        "model": settings.ollama_model,
        "messages": [
            {"role": "system", "content": system_prompt + "\nReturn valid JSON only. Do not wrap it in markdown."},
            {"role": "user", "content": user_prompt},
        ],
        "stream": False,
        "format": "json",
        "options": {"temperature": 0.1},
    }
    async with httpx.AsyncClient(timeout=settings.ollama_timeout_seconds) as client:
        response = await client.post(url, json=payload)
        response.raise_for_status()
    return _parse_json_content(response.json().get("message", {}).get("content"))


async def _litellm_complete_json(system_prompt: str, user_prompt: str) -> dict | None:
    # Imported only when LiteLLM is selected; Ollama-only users do not initialize it.
    from litellm import acompletion

    kwargs = {
        "model": settings.litellm_model,
        "messages": [
            {"role": "system", "content": system_prompt + "\nReturn valid JSON only. Do not wrap it in markdown."},
            {"role": "user", "content": user_prompt},
        ],
        "temperature": 0.1,
        "timeout": settings.litellm_timeout_seconds,
    }
    if settings.litellm_api_key:
        kwargs["api_key"] = settings.litellm_api_key
    if settings.litellm_api_base:
        kwargs["api_base"] = settings.litellm_api_base

    response = await acompletion(**kwargs)
    content = response.choices[0].message.content
    return _parse_json_content(content)


async def complete_json(system_prompt: str, user_prompt: str) -> dict | None:
    """Generate a JSON object through the configured LLM provider.

    Provider selection is controlled by LLM_PROVIDER=ollama|litellm. Any
    provider, transport or parsing failure returns None so callers can use
    their deterministic fallback instead of breaking the API request.
    """
    try:
        if settings.llm_provider == "ollama":
            return await _ollama_complete_json(system_prompt, user_prompt)
        if settings.llm_provider == "litellm":
            return await _litellm_complete_json(system_prompt, user_prompt)
    except Exception:
        # Avoid leaking API keys, prompts or provider internals to API responses.
        return None
    return None


def _provider_details() -> tuple[str, str]:
    if settings.llm_provider == "ollama":
        return "ollama", settings.ollama_model

    if settings.llm_provider == "litellm":
        base_url = (settings.litellm_api_base or "").lower()
        provider = "openrouter" if "openrouter.ai" in base_url else "litellm"
        return provider, settings.litellm_model

    return "unknown", "unknown"


async def complete_json_with_status(
    system_prompt: str,
    user_prompt: str,
) -> tuple[dict | None, dict]:
    """Return generated JSON and metadata about the actual execution."""

    provider, model = _provider_details()

    metadata = {
        "mode": "fallback",
        "provider": provider,
        "model": model,
        "fallback_used": True,
        "fallback_reason": None,
    }

    try:
        if settings.llm_provider == "ollama":
            result = await _ollama_complete_json(system_prompt, user_prompt)
        elif settings.llm_provider == "litellm":
            result = await _litellm_complete_json(system_prompt, user_prompt)
        else:
            metadata["fallback_reason"] = "Unsupported LLM provider"
            return None, metadata

        if not result:
            metadata["fallback_reason"] = (
                "Provider returned empty or invalid JSON"
            )
            return None, metadata

        metadata.update({
            "mode": "ai",
            "fallback_used": False,
            "fallback_reason": None,
        })

        return result, metadata

    except Exception as exc:
        # Log the exception type, but never expose credentials or prompt data.
        metadata["fallback_reason"] = (
            f"Provider request failed: {type(exc).__name__}"
        )
        return None, metadata
