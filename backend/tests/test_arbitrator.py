import pytest

from src.engine.arbitrator import arbitrate
from src.models import ConsensusCell, ConsensusRow, ModelResponse


@pytest.mark.asyncio
async def test_arbitrator_handles_failed_followups(monkeypatch):
    async def fake_reask(model, prompt, temperature=0.2):
        return "The model could not provide a verifiable follow-up under current provider conditions."

    async def fake_web(row):
        return []

    monkeypatch.setattr("src.engine.arbitrator._reask_model", fake_reask)
    monkeypatch.setattr("src.engine.arbitrator._verify_on_web", fake_web)

    responses = [
        ModelResponse(
            model_key="gpt-4o",
            model_name="GPT-4o",
            provider="OpenAI",
            response_text="The tower opened in 1889.",
            latency_ms=10,
            token_count=10,
            normalized_response="The tower opened in 1889.",
        ),
        ModelResponse(
            model_key="claude-sonnet-4",
            model_name="Claude Sonnet 4",
            provider="Anthropic",
            response_text="The tower opened in 1888.",
            latency_ms=12,
            token_count=11,
            normalized_response="The tower opened in 1888.",
        ),
    ]

    matrix = [
        ConsensusRow(
            canonical_claim="The tower opened in 1889.",
            claim_type="date",
            label="CONFLICT",
            supporting_models=["gpt-4o", "claude-sonnet-4"],
            cells=[
                ConsensusCell(model_key="gpt-4o", status="disagree", claim_id="a"),
                ConsensusCell(model_key="claude-sonnet-4", status="disagree", claim_id="b"),
            ],
        )
    ]

    result = await arbitrate(question="When did the Eiffel Tower open?", consensus_rows=matrix, responses=responses)

    assert set(result.metamorphic_consistency.keys()) == {"gpt-4o", "claude-sonnet-4"}
    assert len(result.socratic_results) == 2
    assert len(result.entropy_results) == 2
