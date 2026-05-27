import json

from src.models import (
    ArbitrationResult,
    BenchmarkRunRecord,
    BenchmarkRunRequest,
    BenchmarkRunResult,
    FinalVerdict,
    ModelResponse,
    VerificationResult,
)
from src.services import data_store


def test_append_benchmark_history_persists_latest_first(tmp_path, monkeypatch):
    history_file = tmp_path / "benchmark_history.json"
    monkeypatch.setattr(data_store, "BENCHMARK_HISTORY_FILE", history_file)

    record = BenchmarkRunRecord(
        id="run-1",
        started_at="2026-03-24T00:00:00Z",
        completed_at="2026-03-24T00:01:00Z",
        request=BenchmarkRunRequest(limit=5, concurrency=1),
        result=BenchmarkRunResult(
            cases_evaluated=5,
            domain=None,
            deep_verify=False,
            avg_confidence=80,
            verdict_breakdown={"VERIFIED": 3},
            leaderboard=[],
            domain_breakdown=[],
            case_summaries=[],
        ),
    )

    data_store.append_benchmark_history(record)

    payload = json.loads(history_file.read_text())
    assert payload[0]["id"] == "run-1"


def test_save_and_load_benchmark_artifact(tmp_path, monkeypatch):
    history_dir = tmp_path / "benchmark_runs"
    monkeypatch.setattr(data_store, "BENCHMARK_RUNS_DIR", history_dir)

    record = BenchmarkRunRecord(
        id="artifact-1",
        started_at="2026-03-24T00:00:00Z",
        completed_at="2026-03-24T00:01:00Z",
        request=BenchmarkRunRequest(limit=1, concurrency=1),
        result=BenchmarkRunResult(
            cases_evaluated=1,
            domain=None,
            deep_verify=False,
            avg_confidence=81,
            verdict_breakdown={"VERIFIED": 1},
            leaderboard=[],
            domain_breakdown=[],
            case_summaries=[],
        ),
    )
    verification = VerificationResult(
        question="q",
        case=None,
        model_responses=[
            ModelResponse(
                model_key="gpt-4o",
                model_name="GPT-4o",
                provider="OpenAI",
                response_text="a",
                latency_ms=10,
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
        model_reports=[],
        verdict=FinalVerdict(label="VERIFIED", confidence=81, answer="a", reasoning_summary="b"),
        audit_trail=[],
    )

    data_store.save_benchmark_artifact(record, [verification])
    loaded = data_store.load_benchmark_artifact("artifact-1")

    assert loaded is not None
    assert loaded.record.id == "artifact-1"
    assert loaded.verifications[0].verdict.label == "VERIFIED"
