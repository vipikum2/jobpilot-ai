import pytest

from app.core.config import settings
from app.services import llm_service


def test_parse_json_content_accepts_fenced_json():
    assert llm_service._parse_json_content("```json\n{\"ok\": true}\n```") == {"ok": True}


def test_parse_json_content_rejects_non_object():
    assert llm_service._parse_json_content("[1, 2]") is None
    assert llm_service._parse_json_content("not json") is None


@pytest.mark.asyncio
async def test_complete_json_routes_to_ollama(monkeypatch):
    async def fake_ollama(system_prompt, user_prompt):
        return {"provider": "ollama"}

    monkeypatch.setattr(settings, "llm_provider", "ollama")
    monkeypatch.setattr(llm_service, "_ollama_complete_json", fake_ollama)
    assert await llm_service.complete_json("system", "user") == {"provider": "ollama"}


@pytest.mark.asyncio
async def test_complete_json_routes_to_litellm(monkeypatch):
    async def fake_litellm(system_prompt, user_prompt):
        return {"provider": "litellm"}

    monkeypatch.setattr(settings, "llm_provider", "litellm")
    monkeypatch.setattr(llm_service, "_litellm_complete_json", fake_litellm)
    assert await llm_service.complete_json("system", "user") == {"provider": "litellm"}
