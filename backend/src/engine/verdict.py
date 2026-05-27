from __future__ import annotations

from statistics import mean

from src.models import ArbitrationResult, ConsensusRow, FinalVerdict, ModelReport, ModelResponse


def build_model_reports(
    responses: list[ModelResponse],
    consensus_rows: list[ConsensusRow],
    arbitration: ArbitrationResult,
) -> list[ModelReport]:
    reports: list[ModelReport] = []
    disagreement_counts = {
        response.model_key: sum(
            1
            for row in consensus_rows
            for cell in row.cells
            if cell.model_key == response.model_key and cell.status == "disagree"
        )
        for response in responses
    }
    entropy_lookup = {item.model_key: item for item in arbitration.entropy_results}

    for response in responses:
        issues: list[str] = []
        strengths: list[str] = []
        evidence: list[str] = [f"{response.latency_ms} ms latency", f"{response.token_count} tokens"]

        disagreements = disagreement_counts[response.model_key]
        if disagreements:
            issues.append(f"{disagreements} conflicting claim clusters")
        else:
            strengths.append("Aligned with cross-model consensus")

        entropy_result = entropy_lookup.get(response.model_key)
        entropy_score = entropy_result.score if entropy_result is not None else 0.5
        if entropy_result is None:
            evidence.append("Deep verification skipped")
        elif entropy_score >= 0.65:
            issues.append(f"High semantic entropy ({entropy_score:.2f})")
        else:
            strengths.append(f"Low semantic entropy ({entropy_score:.2f})")

        probe_results = [probe for probe in arbitration.socratic_results if probe.model_key == response.model_key]
        probe_issues = [probe for probe in probe_results if probe.consistency != "stable"]
        if probe_issues:
            issues.append("Socratic probe exposed uncertainty")
        elif probe_results and disagreements:
            strengths.append("Held up under Socratic probing")

        if disagreements >= 2 or entropy_score >= 0.75:
            verdict = "likely_hallucinated"
        elif disagreements == 1:
            verdict = "mixed"
        elif strengths:
            verdict = "aligned"
        else:
            verdict = "insufficient_evidence"

        reports.append(
            ModelReport(
                model_key=response.model_key,
                model_name=response.model_name,
                verdict=verdict,
                strengths=strengths[:3],
                issues=issues[:3],
                evidence=evidence,
            )
        )
    return reports


def generate_final_verdict(
    *,
    question: str,
    consensus_rows: list[ConsensusRow],
    arbitration: ArbitrationResult,
    model_reports: list[ModelReport],
) -> FinalVerdict:
    conflict_count = sum(1 for row in consensus_rows if row.label == "CONFLICT")
    agreement_count = sum(1 for row in consensus_rows if row.label == "AGREEMENT")
    supported_web = sum(1 for item in arbitration.web_evidence if item.verdict == "supported")
    avg_entropy = mean([item.score for item in arbitration.entropy_results]) if arbitration.entropy_results else 0.5
    likely_hallucinated = sum(1 for report in model_reports if report.verdict == "likely_hallucinated")

    confidence = 72
    confidence += min(16, agreement_count * 4)
    confidence -= min(25, conflict_count * 7)
    confidence += min(10, supported_web * 2)
    confidence -= int(avg_entropy * 18)
    confidence -= likely_hallucinated * 4
    confidence = max(5, min(99, confidence))

    if conflict_count == 0 and supported_web > 0 and avg_entropy < 0.45:
        label = "VERIFIED"
    elif conflict_count <= 1 and avg_entropy < 0.55:
        label = "LIKELY_CORRECT"
    elif conflict_count >= 2 or likely_hallucinated >= 2:
        label = "HALLUCINATION_DETECTED"
    else:
        label = "UNCERTAIN"

    top_agreement = next((row.canonical_claim for row in consensus_rows if row.label == "AGREEMENT"), "")
    answer = top_agreement or f"The system could not establish a clean consensus answer for: {question}"
    summary = (
        f"{agreement_count} agreement clusters, {conflict_count} conflicts, "
        f"{supported_web} supportive web hits, average entropy {avg_entropy:.2f}."
    )
    return FinalVerdict(label=label, confidence=confidence, answer=answer, reasoning_summary=summary)
