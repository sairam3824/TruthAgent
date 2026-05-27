import pytest

from src.models import (
    ArbitrationResult,
    BenchmarkRunRequest,
    FinalVerdict,
    HallucinationCase,
    ModelReport,
    ModelResponse,
    VerificationResult,
)
from src.services.benchmark import BenchmarkService


def make_result(case_id: str, domain: str, verdict: str, report_verdict: str, latency: int) -> VerificationResult:
    return VerificationResult(
        question="q",
        case=HallucinationCase(
            id=case_id,
            domain=domain,
            question="q",
            hallucinated_answer="bad",
            correct_answer="good",
            harm_level="medium",
            harm_description="desc",
            source_url="https://example.com",
            detection_difficulty="easy",
        ),
        model_responses=[
            ModelResponse(
                model_key="gpt-4o",
                model_name="GPT-4o",
                provider="OpenAI",
                response_text="a",
                latency_ms=latency,
                token_count=10,
                normalized_response="a",
            )
        ],
        claims=[],
        consensus_matrix=[],
        arbitration=ArbitrationResult(
            metamorphic_consistency={},
            socratic_results=[],
            web_evidence=[],
            fake_citation_flags=[],
            entropy_results=[],
        ),
        model_reports=[
            ModelReport(
                model_key="gpt-4o",
                model_name="GPT-4o",
                verdict=report_verdict,
                strengths=[],
                issues=[],
                evidence=[],
            )
        ],
        verdict=FinalVerdict(label=verdict, confidence=80, answer="good", reasoning_summary="fine"),
        audit_trail=[],
    )


@pytest.mark.asyncio
async def test_benchmark_service_recomputes_leaderboard(monkeypatch):
    results = [
        make_result("1", "LEGAL", "VERIFIED", "aligned", 100),
        make_result("2", "LEGAL", "HALLUCINATION_DETECTED", "likely_hallucinated", 200),
    ]

    class FakeVerificationService:
        def __init__(self):
            self.index = 0

        async def run(self, **kwargs):
            result = results[self.index]
            self.index += 1
            return result

    monkeypatch.setattr(
        "src.services.benchmark.load_cases",
        lambda: [result.case for result in results],
    )

    service = BenchmarkService(FakeVerificationService())
    summary = await service.run(BenchmarkRunRequest(limit=2, concurrency=1))

    assert summary.cases_evaluated == 2
    assert summary.leaderboard[0].model_key == "gpt-4o"
    assert summary.leaderboard[0].hallucination_rate == 0.5
    assert summary.leaderboard[0].verified_rate == 0.5
    assert len(summary.case_summaries) == 2
    assert summary.case_summaries[0].case_id == "2"
