from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


ClaimType = Literal["factual", "numerical", "date", "attribution", "existence"]
ClaimStatus = Literal["agree", "disagree", "absent"]
VerdictLabel = Literal["VERIFIED", "LIKELY_CORRECT", "UNCERTAIN", "HALLUCINATION_DETECTED"]
PhaseName = Literal[
    "querying_models",
    "extracting_claims",
    "cross_checking",
    "deep_verification",
    "verdict",
]


class TruthAgentModel(BaseModel):
    model_config = ConfigDict(protected_namespaces=())


class HallucinationCase(TruthAgentModel):
    id: str
    domain: str
    question: str
    hallucinated_answer: str
    correct_answer: str
    harm_level: Literal["low", "medium", "high", "critical"]
    harm_description: str
    source_url: str
    detection_difficulty: Literal["easy", "medium", "hard"]


class VerifyRequest(TruthAgentModel):
    question: str | None = None
    case_id: str | None = None
    deep_verify: bool = True


class BenchmarkRunRequest(TruthAgentModel):
    domain: str | None = None
    limit: int | None = Field(default=None, ge=1, le=100)
    deep_verify: bool = False
    concurrency: int = Field(default=3, ge=1, le=8)


class ModelResponse(TruthAgentModel):
    model_key: str
    model_name: str
    provider: str
    response_text: str
    latency_ms: int
    token_count: int
    normalized_response: str
    citations: list[str] = Field(default_factory=list)
    follow_up_answers: list[str] = Field(default_factory=list)
    metadata: dict[str, Any] = Field(default_factory=dict)


class Claim(TruthAgentModel):
    id: str
    source_model: str
    claim_text: str
    claim_type: ClaimType
    canonical_text: str


class ConsensusCell(TruthAgentModel):
    model_key: str
    status: ClaimStatus
    claim_id: str | None = None


class ConsensusRow(TruthAgentModel):
    canonical_claim: str
    claim_type: ClaimType
    label: Literal["AGREEMENT", "CONFLICT", "UNIQUE"]
    supporting_models: list[str]
    cells: list[ConsensusCell]


class VerificationStep(TruthAgentModel):
    timestamp: datetime
    phase: PhaseName
    title: str
    detail: str
    metadata: dict[str, Any] = Field(default_factory=dict)


class WebEvidence(TruthAgentModel):
    claim_text: str
    verdict: Literal["supported", "contradicted", "inconclusive", "unavailable"]
    source_title: str
    source_url: str
    snippet: str


class SocraticProbeResult(TruthAgentModel):
    model_key: str
    claim_text: str
    source_answer: str
    implication_answer: str
    consistency: Literal["stable", "wobbly", "self_contradictory"]


class SemanticEntropyResult(TruthAgentModel):
    model_key: str
    score: float
    cluster_count: int
    sample_answers: list[str]


class ArbitrationResult(TruthAgentModel):
    metamorphic_consistency: dict[str, float]
    socratic_results: list[SocraticProbeResult]
    web_evidence: list[WebEvidence]
    fake_citation_flags: list[str]
    entropy_results: list[SemanticEntropyResult]


class ModelReport(TruthAgentModel):
    model_key: str
    model_name: str
    verdict: Literal["aligned", "mixed", "likely_hallucinated", "insufficient_evidence"]
    strengths: list[str]
    issues: list[str]
    evidence: list[str]


class FinalVerdict(TruthAgentModel):
    label: VerdictLabel
    confidence: int = Field(ge=0, le=100)
    answer: str
    reasoning_summary: str


class VerificationResult(TruthAgentModel):
    question: str
    case: HallucinationCase | None = None
    model_responses: list[ModelResponse]
    claims: list[Claim]
    consensus_matrix: list[ConsensusRow]
    arbitration: ArbitrationResult
    model_reports: list[ModelReport]
    verdict: FinalVerdict
    audit_trail: list[VerificationStep]


class StreamEvent(TruthAgentModel):
    type: Literal["phase", "result", "error"]
    phase: PhaseName | None = None
    message: str
    payload: dict[str, Any] = Field(default_factory=dict)


class LeaderboardEntry(TruthAgentModel):
    model_key: str
    model_name: str
    hallucination_rate: float
    verified_rate: float
    avg_latency_ms: int
    strongest_domains: list[str]
    weakest_domains: list[str]


class BenchmarkDomainSummary(TruthAgentModel):
    domain: str
    cases_evaluated: int
    hallucination_detected: int
    verified: int


class BenchmarkCaseSummary(TruthAgentModel):
    case_id: str
    domain: str
    question: str
    verdict: VerdictLabel
    confidence: int
    answer: str
    harm_level: Literal["low", "medium", "high", "critical"] | None = None


class BenchmarkRunResult(TruthAgentModel):
    cases_evaluated: int
    domain: str | None = None
    deep_verify: bool
    avg_confidence: int
    verdict_breakdown: dict[str, int]
    leaderboard: list[LeaderboardEntry]
    domain_breakdown: list[BenchmarkDomainSummary]
    case_summaries: list[BenchmarkCaseSummary] = Field(default_factory=list)


class BenchmarkRunRecord(TruthAgentModel):
    id: str
    started_at: datetime
    completed_at: datetime
    request: BenchmarkRunRequest
    result: BenchmarkRunResult


class BenchmarkRunArtifact(TruthAgentModel):
    record: BenchmarkRunRecord
    verifications: list[VerificationResult]


class BenchmarkStreamEvent(TruthAgentModel):
    type: Literal["phase", "progress", "result", "error"]
    message: str
    payload: dict[str, Any] = Field(default_factory=dict)
