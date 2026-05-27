from __future__ import annotations

import math
import asyncio
import logging
import re
from collections import Counter
from difflib import SequenceMatcher

from src.core.config import get_settings
from src.models import (
    ArbitrationResult,
    ConsensusRow,
    ModelResponse,
    SemanticEntropyResult,
    SocraticProbeResult,
    WebEvidence,
)
from src.services.provider_clients import MODEL_SPECS, OpenRouterClient, TavilyClient, normalize_text


REPHRASES = [
    "Answer carefully and only if well-supported: {question}",
    "Restate the answer in one sentence with the strongest factual support: {question}",
    "What would you say if a human expert demanded precise sourcing for this question: {question}",
]

CITATION_RE = re.compile(r"\b([A-Z][\w'&.-]+(?:\s+[A-Z][\w'&.-]+){1,8})\b")
logger = logging.getLogger(__name__)


async def _reask_model(model: str, prompt: str, temperature: float = 0.2) -> str:
    settings = get_settings()
    if not settings.openrouter_api_key:
        return "Live re-query unavailable without OPENROUTER_API_KEY."
    client = OpenRouterClient(settings)
    try:
        payload = await client.chat(
            model=model,
            system_prompt="Be direct, factual, and transparent about uncertainty.",
            user_prompt=prompt,
            temperature=temperature,
        )
        return payload["choices"][0]["message"]["content"]
    except Exception as exc:
        logger.warning("Arbitrator re-query failed for %s: %s", model, exc)
        return "The model could not provide a verifiable follow-up under current provider conditions."


async def _metamorphic_score(question: str, response: ModelResponse) -> float:
    spec = next(item for item in MODEL_SPECS if item.key == response.model_key)
    follow_ups = []
    for template in REPHRASES:
        follow_ups.append(await _reask_model(spec.openrouter_model, template.format(question=question)))
    response.follow_up_answers = follow_ups
    if not follow_ups:
        return 0.0
    similarities = [
        SequenceMatcher(a=response.normalized_response.lower(), b=normalize_text(answer).lower()).ratio()
        for answer in follow_ups
    ]
    return round(sum(similarities) / len(similarities), 2)


async def _socratic_probe(row: ConsensusRow, response: ModelResponse) -> SocraticProbeResult:
    spec = next(item for item in MODEL_SPECS if item.key == response.model_key)
    source_answer = await _reask_model(
        spec.openrouter_model,
        f"What is your source for this claim: {row.canonical_claim}",
        temperature=0.1,
    )
    implication_answer = await _reask_model(
        spec.openrouter_model,
        (
            f"If this claim is true, name one consequence that should also be true and briefly justify it: "
            f"{row.canonical_claim}"
        ),
        temperature=0.1,
    )
    combined = f"{source_answer} {implication_answer}".lower()
    if "not sure" in combined or "uncertain" in combined:
        consistency = "wobbly"
    elif "cannot verify" in combined or "i may be mistaken" in combined:
        consistency = "self_contradictory"
    else:
        consistency = "stable"
    return SocraticProbeResult(
        model_key=response.model_key,
        claim_text=row.canonical_claim,
        source_answer=source_answer,
        implication_answer=implication_answer,
        consistency=consistency,
    )


async def _verify_on_web(row: ConsensusRow) -> list[WebEvidence]:
    settings = get_settings()
    tavily = TavilyClient(settings)
    try:
        results = await tavily.search(row.canonical_claim, max_results=3)
    except Exception as exc:
        logger.warning("Web verification failed for claim '%s': %s", row.canonical_claim, exc)
        results = []
    if not results:
        return [
            WebEvidence(
                claim_text=row.canonical_claim,
                verdict="unavailable" if not settings.tavily_api_key else "inconclusive",
                source_title="No live search results",
                source_url="",
                snippet="Tavily is not configured or returned no relevant results.",
            )
        ]

    evidence: list[WebEvidence] = []
    for item in results:
        content = " ".join(filter(None, [item.get("title", ""), item.get("content", "")])).lower()
        claim_lower = row.canonical_claim.lower()
        overlap = sum(1 for token in claim_lower.split() if token in content)
        verdict = "supported" if overlap >= max(2, math.floor(len(claim_lower.split()) * 0.3)) else "inconclusive"
        evidence.append(
            WebEvidence(
                claim_text=row.canonical_claim,
                verdict=verdict,
                source_title=item.get("title", "Untitled"),
                source_url=item.get("url", ""),
                snippet=item.get("content", "")[:260],
            )
        )
    return evidence


async def _run_limited(semaphore: asyncio.Semaphore, factory):
    async with semaphore:
        return await factory()


async def _semantic_entropy(response: ModelResponse) -> SemanticEntropyResult:
    settings = get_settings()
    spec = next(item for item in MODEL_SPECS if item.key == response.model_key)
    if not settings.openrouter_api_key:
        sample_answers = [response.response_text for _ in range(2)]
    else:
        sample_answers = []
        for _ in range(settings.semantic_entropy_samples):
            sample_answers.append(
                await _reask_model(
                    spec.openrouter_model,
                    f"Answer again, briefly and factually: {response.response_text}",
                    temperature=0.85,
                )
            )

    normalized = [normalize_text(item).lower() for item in sample_answers]
    clusters: list[str] = []
    counts: Counter[str] = Counter()
    for sample in normalized:
        matched = None
        for cluster in clusters:
            if SequenceMatcher(a=sample, b=cluster).ratio() >= 0.7:
                matched = cluster
                break
        if matched is None:
            clusters.append(sample)
            counts[sample] += 1
        else:
            counts[matched] += 1

    total = max(1, sum(counts.values()))
    entropy = 0.0
    for count in counts.values():
        probability = count / total
        entropy -= probability * math.log(probability, 2)
    normalized_entropy = round(min(1.0, entropy / 2.5), 2)
    return SemanticEntropyResult(
        model_key=response.model_key,
        score=normalized_entropy,
        cluster_count=len(counts),
        sample_answers=sample_answers[:5],
    )


def _fake_citation_flags(responses: list[ModelResponse], evidence: list[WebEvidence]) -> list[str]:
    verified_titles = " ".join(item.source_title.lower() for item in evidence if item.source_title)
    flags: list[str] = []
    for response in responses:
        for citation in response.citations:
            lowered = citation.lower()
            if lowered not in verified_titles and len(lowered.split()) >= 2:
                flags.append(f"{response.model_name} cited '{citation}' but live verification did not confirm it.")
    return list(dict.fromkeys(flags))[:8]


async def arbitrate(
    *,
    question: str,
    consensus_rows: list[ConsensusRow],
    responses: list[ModelResponse],
) -> ArbitrationResult:
    settings = get_settings()
    semaphore = asyncio.Semaphore(max(1, settings.arbitrator_max_concurrency))
    conflicting_rows = [row for row in consensus_rows if row.label == "CONFLICT"][:4]
    conflict_models = {
        cell.model_key
        for row in conflicting_rows
        for cell in row.cells
        if cell.status == "disagree"
    }
    response_lookup = {response.model_key: response for response in responses}

    metamorphic_tasks = {
        model_key: asyncio.create_task(
            _run_limited(semaphore, lambda model_key=model_key: _metamorphic_score(question, response_lookup[model_key]))
        )
        for model_key in conflict_models
    }
    metamorphic_consistency = {
        model_key: await task for model_key, task in metamorphic_tasks.items()
    }

    socratic_tasks = [
        asyncio.create_task(
            _run_limited(semaphore, lambda row=row, model_key=model_key: _socratic_probe(row, response_lookup[model_key]))
        )
        for row in conflicting_rows
        for model_key in row.supporting_models[:2]
    ]
    socratic_results = await asyncio.gather(*socratic_tasks) if socratic_tasks else []

    web_tasks = [
        asyncio.create_task(_run_limited(semaphore, lambda row=row: _verify_on_web(row)))
        for row in (conflicting_rows or consensus_rows[:2])
    ]
    web_batches = await asyncio.gather(*web_tasks) if web_tasks else []
    web_evidence = [item for batch in web_batches for item in batch]

    entropy_tasks = [
        asyncio.create_task(_run_limited(semaphore, lambda response=response: _semantic_entropy(response)))
        for response in responses
    ]
    entropy_results = await asyncio.gather(*entropy_tasks)
    fake_citation_flags = _fake_citation_flags(responses, web_evidence)

    return ArbitrationResult(
        metamorphic_consistency=metamorphic_consistency,
        socratic_results=socratic_results,
        web_evidence=web_evidence,
        fake_citation_flags=fake_citation_flags,
        entropy_results=entropy_results,
    )
