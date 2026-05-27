import pytest

from src.engine.query import _query_single_model, query_models
from src.models import HallucinationCase, ModelResponse


@pytest.mark.asyncio
async def test_query_fallback_hides_raw_provider_error(monkeypatch):
    class BrokenClient:
        def __init__(self, settings):
            pass

        async def chat(self, **kwargs):
            raise RuntimeError("secret upstream token leak")

    monkeypatch.setattr("src.engine.query.OpenRouterClient", BrokenClient)
    monkeypatch.setattr("src.engine.query.get_settings", lambda: type("S", (), {"openrouter_api_key": "x"})())

    result = await _query_single_model(
        "Was Mata v. Avianca real?",
        "gpt-4o",
        HallucinationCase(
            id="case-1",
            domain="LEGAL",
            question="Was Mata v. Avianca real?",
            hallucinated_answer="No, it was fictional.",
            correct_answer="Yes, it was a real sanctions case.",
            harm_level="high",
            harm_description="Bad legal research.",
            source_url="https://example.com",
            detection_difficulty="easy",
        ),
    )

    assert result.metadata["mode"] == "fallback"
    assert "secret upstream token leak" not in result.response_text
    assert "fallback triggered" in result.response_text.lower()


@pytest.mark.asyncio
async def test_query_models_respects_active_model_keys(monkeypatch):
    async def fake_query_single_model(question, model_key, case):
        return ModelResponse(
            model_key=model_key,
            model_name=model_key,
            provider="test",
            response_text=question,
            latency_ms=1,
            token_count=1,
            normalized_response=question,
        )

    monkeypatch.setattr("src.engine.query._query_single_model", fake_query_single_model)
    monkeypatch.setattr(
        "src.engine.query.get_settings",
        lambda: type("S", (), {"active_model_keys": "gpt-4o,gemini-2.5-pro,deepseek-r1"})(),
    )

    responses = await query_models("Is this configurable?")

    assert [response.model_key for response in responses] == [
        "gpt-4o",
        "gemini-2.5-pro",
        "deepseek-r1",
    ]
