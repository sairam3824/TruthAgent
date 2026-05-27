from __future__ import annotations

import asyncio
import inspect
from contextlib import suppress
from datetime import datetime, timezone
from typing import AsyncIterator, Awaitable, Callable

import orjson

from src.engine.arbitrator import arbitrate
from src.engine.claims import extract_claims
from src.engine.comparator import compare_claims
from src.engine.query import query_models
from src.engine.verdict import build_model_reports, generate_final_verdict
from src.core.config import get_settings
from src.models import (
    ArbitrationResult,
    ModelResponse,
    SemanticEntropyResult,
    StreamEvent,
    VerificationResult,
    VerificationStep,
)
from src.services.provider_clients import get_active_model_specs
from src.services.data_store import load_cases_by_id

EventEmitter = Callable[[StreamEvent], Awaitable[None] | None]


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def _build_lightweight_arbitration(responses: list[ModelResponse]) -> ArbitrationResult:
    return ArbitrationResult(
        metamorphic_consistency={},
        socratic_results=[],
        web_evidence=[],
        fake_citation_flags=[],
        entropy_results=[
            SemanticEntropyResult(
                model_key=response.model_key,
                score=0.5,
                cluster_count=1,
                sample_answers=[response.response_text],
            )
            for response in responses
        ],
    )


class VerificationService:
    def __init__(self):
        self.case_lookup = load_cases_by_id()

    async def _emit(self, emitter: EventEmitter | None, event: StreamEvent) -> None:
        if emitter is None:
            return
        maybe_awaitable = emitter(event)
        if inspect.isawaitable(maybe_awaitable):
            await maybe_awaitable

    async def run(
        self,
        *,
        question: str,
        case_id: str | None = None,
        deep_verify: bool = True,
        emitter: EventEmitter | None = None,
    ) -> VerificationResult:
        case = self.case_lookup.get(case_id) if case_id else None
        effective_question = question or (case.question if case else "")
        audit: list[VerificationStep] = []
        active_model_count = len(get_active_model_specs(get_settings()))

        def step(phase, title, detail, metadata=None):
            audit.append(
                VerificationStep(
                    timestamp=utc_now(),
                    phase=phase,
                    title=title,
                    detail=detail,
                    metadata=metadata or {},
                )
            )

        step(
            "querying_models",
            "Dispatching model requests",
            f"Sending the question to {active_model_count} models in parallel.",
        )
        await self._emit(
            emitter,
            StreamEvent(
                type="phase",
                phase="querying_models",
                message=f"Dispatching the same question to {active_model_count} models in parallel.",
                payload={"question": effective_question, "case_id": case_id},
            ),
        )
        model_responses = await query_models(effective_question, case)
        step(
            "querying_models",
            "Model responses received",
            "Collected normalized answers, latency, and token estimates.",
            {"models": [response.model_key for response in model_responses]},
        )
        await self._emit(
            emitter,
            StreamEvent(
                type="phase",
                phase="querying_models",
                message="Model responses collected with latency and token counts.",
                payload={
                    "models": [
                        {
                            "model_key": response.model_key,
                            "latency_ms": response.latency_ms,
                            "token_count": response.token_count,
                            "mode": response.metadata.get("mode", "unknown"),
                        }
                        for response in model_responses
                    ]
                },
            ),
        )

        step("extracting_claims", "Extracting claims", "Breaking each answer into atomic factual claims.")
        await self._emit(
            emitter,
            StreamEvent(
                type="phase",
                phase="extracting_claims",
                message="Extracting atomic factual claims from each model response.",
            ),
        )
        claims = extract_claims(model_responses)
        step("extracting_claims", "Claims extracted", f"Generated {len(claims)} candidate claims.")
        await self._emit(
            emitter,
            StreamEvent(
                type="phase",
                phase="extracting_claims",
                message=f"Extracted {len(claims)} candidate claims for comparison.",
                payload={"claim_count": len(claims)},
            ),
        )

        step("cross_checking", "Comparing claims", "Clustering semantically similar claims across models.")
        await self._emit(
            emitter,
            StreamEvent(
                type="phase",
                phase="cross_checking",
                message="Clustering semantically similar claims and scoring agreement.",
            ),
        )
        consensus_matrix = compare_claims(claims, [response.model_key for response in model_responses])
        conflict_count = sum(1 for row in consensus_matrix if row.label == "CONFLICT")
        agreement_count = sum(1 for row in consensus_matrix if row.label == "AGREEMENT")
        step(
            "cross_checking",
            "Consensus matrix built",
            f"Detected {conflict_count} conflicting clusters and {agreement_count} agreement clusters.",
        )
        await self._emit(
            emitter,
            StreamEvent(
                type="phase",
                phase="cross_checking",
                message=f"Consensus matrix built with {conflict_count} conflicts and {agreement_count} agreement clusters.",
                payload={"conflict_count": conflict_count, "agreement_count": agreement_count},
            ),
        )

        if deep_verify:
            step(
                "deep_verification",
                "Running arbitrator",
                "Applying metamorphic checks, probing, web verification, and entropy scoring.",
            )
            await self._emit(
                emitter,
                StreamEvent(
                    type="phase",
                    phase="deep_verification",
                    message="Running arbitrator: metamorphic tests, Socratic probes, web evidence, and entropy scoring.",
                ),
            )
            arbitration = await arbitrate(question=effective_question, consensus_rows=consensus_matrix, responses=model_responses)
            step(
                "deep_verification",
                "Arbitrator completed",
                f"Evaluated {len(arbitration.web_evidence)} evidence items and {len(arbitration.socratic_results)} Socratic probes.",
            )
            await self._emit(
                emitter,
                StreamEvent(
                    type="phase",
                    phase="deep_verification",
                    message="Arbitrator finished conflict probing and evidence collection.",
                    payload={
                        "web_evidence_count": len(arbitration.web_evidence),
                        "socratic_probe_count": len(arbitration.socratic_results),
                        "fake_citation_flags": len(arbitration.fake_citation_flags),
                    },
                ),
            )
        else:
            arbitration = _build_lightweight_arbitration(model_responses)
            step(
                "deep_verification",
                "Deep verification skipped",
                "Using consensus-only mode without metamorphic checks, Socratic probes, or live web verification.",
            )
            await self._emit(
                emitter,
                StreamEvent(
                    type="phase",
                    phase="deep_verification",
                    message="Deep verification skipped; using consensus-only mode.",
                    payload={
                        "skipped": True,
                        "web_evidence_count": 0,
                        "socratic_probe_count": 0,
                        "fake_citation_flags": 0,
                    },
                ),
            )

        model_reports = build_model_reports(model_responses, consensus_matrix, arbitration)
        verdict = generate_final_verdict(
            question=effective_question,
            consensus_rows=consensus_matrix,
            arbitration=arbitration,
            model_reports=model_reports,
        )
        step("verdict", "Verdict generated", f"{verdict.label} with confidence {verdict.confidence}%.")
        await self._emit(
            emitter,
            StreamEvent(
                type="phase",
                phase="verdict",
                message=f"Verdict generated: {verdict.label} at {verdict.confidence}% confidence.",
                payload={"label": verdict.label, "confidence": verdict.confidence},
            ),
        )

        return VerificationResult(
            question=effective_question,
            case=case,
            model_responses=model_responses,
            claims=claims,
            consensus_matrix=consensus_matrix,
            arbitration=arbitration,
            model_reports=model_reports,
            verdict=verdict,
            audit_trail=audit,
        )

    async def stream(
        self,
        *,
        question: str,
        case_id: str | None = None,
        deep_verify: bool = True,
    ) -> AsyncIterator[bytes]:
        queue: asyncio.Queue[StreamEvent | None] = asyncio.Queue()

        async def emitter(event: StreamEvent) -> None:
            await queue.put(event)

        async def worker() -> None:
            try:
                result = await self.run(question=question, case_id=case_id, deep_verify=deep_verify, emitter=emitter)
                await queue.put(
                    StreamEvent(
                        type="result",
                        phase=None,
                        message="Verification completed.",
                        payload=result.model_dump(mode="json"),
                    )
                )
            except asyncio.CancelledError:
                return
            except Exception as exc:
                await queue.put(StreamEvent(type="error", phase=None, message=str(exc), payload={}))
            finally:
                await queue.put(None)

        task = asyncio.create_task(worker())
        try:
            while True:
                event = await queue.get()
                if event is None:
                    break
                yield orjson.dumps(event.model_dump(mode="json")) + b"\n"
        except asyncio.CancelledError:
            task.cancel()
            raise
        finally:
            if not task.done():
                task.cancel()
            with suppress(asyncio.CancelledError):
                await task
