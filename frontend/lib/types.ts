export type PhaseName =
  | "querying_models"
  | "extracting_claims"
  | "cross_checking"
  | "deep_verification"
  | "verdict";

export type VerdictLabel =
  | "VERIFIED"
  | "LIKELY_CORRECT"
  | "UNCERTAIN"
  | "HALLUCINATION_DETECTED";

export type HallucinationCase = {
  id: string;
  domain: string;
  question: string;
  hallucinated_answer: string;
  correct_answer: string;
  harm_level: "low" | "medium" | "high" | "critical";
  harm_description: string;
  source_url: string;
  detection_difficulty: "easy" | "medium" | "hard";
};

export type ModelResponse = {
  model_key: string;
  model_name: string;
  provider: string;
  response_text: string;
  latency_ms: number;
  token_count: number;
  normalized_response: string;
  citations: string[];
  follow_up_answers: string[];
};

export type Claim = {
  id: string;
  source_model: string;
  claim_text: string;
  claim_type: "factual" | "numerical" | "date" | "attribution" | "existence";
  canonical_text: string;
};

export type ConsensusCell = {
  model_key: string;
  status: "agree" | "disagree" | "absent";
  claim_id: string | null;
};

export type ConsensusRow = {
  canonical_claim: string;
  claim_type: Claim["claim_type"];
  label: "AGREEMENT" | "CONFLICT" | "UNIQUE";
  supporting_models: string[];
  cells: ConsensusCell[];
};

export type VerificationStep = {
  timestamp: string;
  phase: PhaseName;
  title: string;
  detail: string;
};

export type WebEvidence = {
  claim_text: string;
  verdict: "supported" | "contradicted" | "inconclusive" | "unavailable";
  source_title: string;
  source_url: string;
  snippet: string;
};

export type SocraticProbeResult = {
  model_key: string;
  claim_text: string;
  source_answer: string;
  implication_answer: string;
  consistency: "stable" | "wobbly" | "self_contradictory";
};

export type SemanticEntropyResult = {
  model_key: string;
  score: number;
  cluster_count: number;
  sample_answers: string[];
};

export type ArbitrationResult = {
  metamorphic_consistency: Record<string, number>;
  socratic_results: SocraticProbeResult[];
  web_evidence: WebEvidence[];
  fake_citation_flags: string[];
  entropy_results: SemanticEntropyResult[];
};

export type ModelReport = {
  model_key: string;
  model_name: string;
  verdict: "aligned" | "mixed" | "likely_hallucinated" | "insufficient_evidence";
  strengths: string[];
  issues: string[];
  evidence: string[];
};

export type FinalVerdict = {
  label: VerdictLabel;
  confidence: number;
  answer: string;
  reasoning_summary: string;
};

export type VerificationResult = {
  question: string;
  case: HallucinationCase | null;
  model_responses: ModelResponse[];
  claims: Claim[];
  consensus_matrix: ConsensusRow[];
  arbitration: ArbitrationResult;
  model_reports: ModelReport[];
  verdict: FinalVerdict;
  audit_trail: VerificationStep[];
};

export type LeaderboardEntry = {
  model_key: string;
  model_name: string;
  hallucination_rate: number;
  verified_rate: number;
  avg_latency_ms: number;
  strongest_domains: string[];
  weakest_domains: string[];
};

export type BenchmarkDomainSummary = {
  domain: string;
  cases_evaluated: number;
  hallucination_detected: number;
  verified: number;
};

export type BenchmarkCaseSummary = {
  case_id: string;
  domain: string;
  question: string;
  verdict: VerdictLabel;
  confidence: number;
  answer: string;
  harm_level: "low" | "medium" | "high" | "critical" | null;
};

export type BenchmarkRunResult = {
  cases_evaluated: number;
  domain: string | null;
  deep_verify: boolean;
  avg_confidence: number;
  verdict_breakdown: Record<string, number>;
  leaderboard: LeaderboardEntry[];
  domain_breakdown: BenchmarkDomainSummary[];
  case_summaries: BenchmarkCaseSummary[];
};

export type BenchmarkRunRequest = {
  domain?: string;
  limit?: number;
  deep_verify?: boolean;
  concurrency?: number;
};

export type BenchmarkRunRecord = {
  id: string;
  started_at: string;
  completed_at: string;
  request: BenchmarkRunRequest;
  result: BenchmarkRunResult;
};

export type BenchmarkRunArtifact = {
  record: BenchmarkRunRecord;
  verifications: VerificationResult[];
};

export type BenchmarkStreamEvent = {
  type: "phase" | "progress" | "result" | "error";
  message: string;
  payload: Record<string, unknown>;
};

export type StreamEvent = {
  type: "phase" | "result" | "error";
  phase: PhaseName | null;
  message: string;
  payload: Record<string, unknown>;
};
