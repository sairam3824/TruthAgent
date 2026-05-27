from __future__ import annotations

import asyncio
import inspect
from datetime import datetime, timezone
from hashlib import md5
from collections import defaultdict
from statistics import mean
from typing import Awaitable, Callable

from src.models import (
    BenchmarkCaseSummary,
    BenchmarkDomainSummary,
    BenchmarkRunRequest,
    BenchmarkRunRecord,
    BenchmarkRunResult,
    BenchmarkStreamEvent,
    LeaderboardEntry,
    VerificationResult,
)
from src.services.data_store import append_benchmark_history, load_cases, save_benchmark_artifact
from src.services.verification import VerificationService

BenchmarkEmitter = Callable[[BenchmarkStreamEvent], Awaitable[None] | None]


def _score_domain(report_verdict: str) -> int:
    return {
        "aligned": 2,
        "mixed": 0,
        "insufficient_evidence": -1,
        "likely_hallucinated": -2,
    }.get(report_verdict, 0)


def _build_leaderboard(results: list[VerificationResult]) -> list[LeaderboardEntry]:
    if not results:
        return []

    model_stats: dict[str, dict] = {}
    for verification in results:
        domain = verification.case.domain if verification.case else "CUSTOM"
        responses_by_model = {item.model_key: item for item in verification.model_responses}

        for report in verification.model_reports:
            stats = model_stats.setdefault(
                report.model_key,
                {
                    "model_name": report.model_name,
                    "total": 0,
                    "hallucinated": 0,
                    "verified": 0,
                    "latencies": [],
                    "domain_scores": defaultdict(list),
                },
            )
            stats["total"] += 1
            stats["hallucinated"] += int(report.verdict == "likely_hallucinated")
            stats["verified"] += int(report.verdict == "aligned")
            response = responses_by_model.get(report.model_key)
            if response is not None:
                stats["latencies"].append(response.latency_ms)
            stats["domain_scores"][domain].append(_score_domain(report.verdict))

    entries: list[LeaderboardEntry] = []
    for model_key, stats in model_stats.items():
        total = max(1, stats["total"])
        domain_means = {
            domain: mean(scores) if scores else 0.0 for domain, scores in stats["domain_scores"].items()
        }
        strongest = [name for name, _ in sorted(domain_means.items(), key=lambda item: (-item[1], item[0]))[:3]]
        weakest = [name for name, _ in sorted(domain_means.items(), key=lambda item: (item[1], item[0]))[:3]]
        entries.append(
            LeaderboardEntry(
                model_key=model_key,
                model_name=stats["model_name"],
                hallucination_rate=round(stats["hallucinated"] / total, 3),
                verified_rate=round(stats["verified"] / total, 3),
                avg_latency_ms=int(mean(stats["latencies"])) if stats["latencies"] else 0,
                strongest_domains=strongest,
                weakest_domains=weakest,
            )
        )

    return sorted(entries, key=lambda item: (item.hallucination_rate, -item.verified_rate, item.avg_latency_ms))


class BenchmarkService:
    def __init__(self, verification_service: VerificationService):
        self.verification_service = verification_service

    async def _emit(self, emitter: BenchmarkEmitter | None, event: BenchmarkStreamEvent) -> None:
        if emitter is None:
            return
        maybe_awaitable = emitter(event)
        if inspect.isawaitable(maybe_awaitable):
            await maybe_awaitable

    def _select_cases(self, request: BenchmarkRunRequest):
        cases = load_cases()
        if request.domain:
            cases = [item for item in cases if item.domain == request.domain]
        if request.limit is not None:
            cases = cases[: request.limit]
        return cases

    def _build_summary(self, request: BenchmarkRunRequest, results: list[VerificationResult]) -> BenchmarkRunResult:
        verdict_breakdown: dict[str, int] = defaultdict(int)
        domain_rollup: dict[str, dict[str, int]] = defaultdict(
            lambda: {"cases_evaluated": 0, "hallucination_detected": 0, "verified": 0}
        )
        for item in results:
            verdict_breakdown[item.verdict.label] += 1
            domain = item.case.domain if item.case else "CUSTOM"
            domain_rollup[domain]["cases_evaluated"] += 1
            domain_rollup[domain]["hallucination_detected"] += int(item.verdict.label == "HALLUCINATION_DETECTED")
            domain_rollup[domain]["verified"] += int(item.verdict.label == "VERIFIED")

        domain_breakdown = [
            BenchmarkDomainSummary(domain=domain, **stats)
            for domain, stats in sorted(domain_rollup.items(), key=lambda item: item[0])
        ]

        avg_confidence = int(mean([item.verdict.confidence for item in results])) if results else 0
        case_summaries = sorted(
            [
                BenchmarkCaseSummary(
                    case_id=item.case.id if item.case else "custom",
                    domain=item.case.domain if item.case else "CUSTOM",
                    question=item.question,
                    verdict=item.verdict.label,
                    confidence=item.verdict.confidence,
                    answer=item.verdict.answer,
                    harm_level=item.case.harm_level if item.case else None,
                )
                for item in results
            ],
            key=lambda item: (
                {"HALLUCINATION_DETECTED": 0, "UNCERTAIN": 1, "LIKELY_CORRECT": 2, "VERIFIED": 3}[item.verdict],
                -item.confidence,
                item.case_id,
            ),
        )
        return BenchmarkRunResult(
            cases_evaluated=len(results),
            domain=request.domain,
            deep_verify=request.deep_verify,
            avg_confidence=avg_confidence,
            verdict_breakdown=dict(verdict_breakdown),
            leaderboard=_build_leaderboard(results),
            domain_breakdown=domain_breakdown,
            case_summaries=case_summaries,
        )

    async def run(self, request: BenchmarkRunRequest, emitter: BenchmarkEmitter | None = None) -> BenchmarkRunResult:
        cases = self._select_cases(request)
        started_at = datetime.now(timezone.utc)
        await self._emit(
            emitter,
            BenchmarkStreamEvent(
                type="phase",
                message="Starting benchmark run.",
                payload={"cases": len(cases), "domain": request.domain or "ALL", "deep_verify": request.deep_verify},
            ),
        )

        semaphore = asyncio.Semaphore(request.concurrency)

        async def run_case(case):
            async with semaphore:
                return await self.verification_service.run(
                    question=case.question,
                    case_id=case.id,
                    deep_verify=request.deep_verify,
                )

        tasks = [asyncio.create_task(run_case(case)) for case in cases]
        results: list[VerificationResult] = []
        total = len(tasks)
        completed = 0
        for task in asyncio.as_completed(tasks):
            result = await task
            results.append(result)
            completed += 1
            await self._emit(
                emitter,
                BenchmarkStreamEvent(
                    type="progress",
                    message=f"Processed {completed} of {total} benchmark cases.",
                    payload={
                        "completed": completed,
                        "total": total,
                        "last_case_id": result.case.id if result.case else None,
                        "last_verdict": result.verdict.label,
                    },
                ),
            )

        summary = self._build_summary(request, results)
        record = BenchmarkRunRecord(
            id=md5(f"{started_at.isoformat()}:{request.domain}:{summary.cases_evaluated}".encode("utf-8")).hexdigest()[:12],
            started_at=started_at,
            completed_at=datetime.now(timezone.utc),
            request=request,
            result=summary,
        )
        append_benchmark_history(record)
        save_benchmark_artifact(record, results)
        await self._emit(
            emitter,
            BenchmarkStreamEvent(
                type="result",
                message="Benchmark run completed.",
                payload=record.model_dump(mode="json"),
            ),
        )
        return summary

    async def stream(self, request: BenchmarkRunRequest):
        queue: asyncio.Queue[BenchmarkStreamEvent | None] = asyncio.Queue()

        async def emitter(event: BenchmarkStreamEvent) -> None:
            await queue.put(event)

        async def worker() -> None:
            try:
                await self.run(request, emitter=emitter)
            except Exception as exc:
                await queue.put(BenchmarkStreamEvent(type="error", message=str(exc), payload={}))
            finally:
                await queue.put(None)

        task = asyncio.create_task(worker())
        try:
            while True:
                event = await queue.get()
                if event is None:
                    break
                yield event
        finally:
            if not task.done():
                task.cancel()
