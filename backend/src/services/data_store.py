from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

from src.models import BenchmarkRunArtifact, BenchmarkRunRecord, HallucinationCase, LeaderboardEntry, VerificationResult


DATA_DIR = Path(__file__).resolve().parents[2] / "data"
CASES_DIR = DATA_DIR / "cases"
LEADERBOARD_FILE = DATA_DIR / "leaderboard.json"
BENCHMARK_HISTORY_FILE = DATA_DIR / "benchmark_history.json"
BENCHMARK_RUNS_DIR = DATA_DIR / "benchmark_runs"


def _load_json(path: Path):
    with path.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def _write_json(path: Path, payload) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as handle:
        json.dump(payload, handle, ensure_ascii=True, indent=2)


@lru_cache
def load_cases() -> list[HallucinationCase]:
    cases: list[HallucinationCase] = []
    for path in sorted(CASES_DIR.glob("*.json")):
        payload = _load_json(path)
        if isinstance(payload, list):
            cases.extend(HallucinationCase.model_validate(item) for item in payload)
    return sorted(cases, key=lambda item: (item.domain, item.id))


@lru_cache
def load_cases_by_id() -> dict[str, HallucinationCase]:
    return {case.id: case for case in load_cases()}


@lru_cache
def load_leaderboard() -> list[LeaderboardEntry]:
    if not LEADERBOARD_FILE.exists():
        return []
    return [LeaderboardEntry.model_validate(item) for item in _load_json(LEADERBOARD_FILE)]


def load_benchmark_history() -> list[BenchmarkRunRecord]:
    if not BENCHMARK_HISTORY_FILE.exists():
        return []
    payload = _load_json(BENCHMARK_HISTORY_FILE)
    return [BenchmarkRunRecord.model_validate(item) for item in payload]


def append_benchmark_history(record: BenchmarkRunRecord, *, limit: int = 12) -> None:
    history = load_benchmark_history()
    history.insert(0, record)
    trimmed = history[:limit]
    _write_json(BENCHMARK_HISTORY_FILE, [item.model_dump(mode="json") for item in trimmed])


def save_benchmark_artifact(record: BenchmarkRunRecord, verifications: list[VerificationResult]) -> None:
    BENCHMARK_RUNS_DIR.mkdir(parents=True, exist_ok=True)
    artifact = BenchmarkRunArtifact(record=record, verifications=verifications)
    _write_json(BENCHMARK_RUNS_DIR / f"{record.id}.json", artifact.model_dump(mode="json"))


def load_benchmark_artifact(run_id: str) -> BenchmarkRunArtifact | None:
    path = BENCHMARK_RUNS_DIR / f"{run_id}.json"
    if not path.exists():
        return None
    return BenchmarkRunArtifact.model_validate(_load_json(path))
