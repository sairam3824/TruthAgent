"use client";

import { startTransition, useEffect, useMemo, useState } from "react";
import { AlertCircle, CheckCircle2, Radar, ShieldAlert, Telescope } from "lucide-react";

import { ArbitrationPanel } from "@/components/arbitration-panel";
import { AuditTrail } from "@/components/audit-trail";
import { BenchmarkRunner } from "@/components/benchmark-runner";
import { CaseExplorer } from "@/components/case-explorer";
import { CaseSummary } from "@/components/case-summary";
import { ClaimsMatrix } from "@/components/claims-matrix";
import { Leaderboard } from "@/components/leaderboard";
import { ModelReports } from "@/components/model-reports";
import { PhaseStrip } from "@/components/phase-strip";
import { VerdictCard } from "@/components/verdict-card";
import { getCases, getLeaderboard, streamVerification } from "@/lib/api";
import {
  BenchmarkRunRecord,
  BenchmarkRunResult,
  HallucinationCase,
  LeaderboardEntry,
  PhaseName,
  StreamEvent,
  VerificationResult
} from "@/lib/types";

const phaseOrder: PhaseName[] = [
  "querying_models",
  "extracting_claims",
  "cross_checking",
  "deep_verification",
  "verdict"
];

export default function Page() {
  const [question, setQuestion] = useState("");
  const [cases, setCases] = useState<HallucinationCase[]>([]);
  const [leaderboard, setLeaderboard] = useState<LeaderboardEntry[]>([]);
  const [leaderboardLabel, setLeaderboardLabel] = useState("Seeded benchmark summary");
  const [benchmarkHistory, setBenchmarkHistory] = useState<BenchmarkRunRecord[]>([]);
  const [selectedCase, setSelectedCase] = useState<HallucinationCase | null>(null);
  const [result, setResult] = useState<VerificationResult | null>(null);
  const [streamLog, setStreamLog] = useState<StreamEvent[]>([]);
  const [activePhase, setActivePhase] = useState<PhaseName | null>(null);
  const [completePhases, setCompletePhases] = useState<PhaseName[]>([]);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  function handleExportResult() {
    if (!result) {
      return;
    }
    const blob = new Blob([JSON.stringify(result, null, 2)], { type: "application/json" });
    const url = URL.createObjectURL(blob);
    const anchor = document.createElement("a");
    anchor.href = url;
    anchor.download = `truthagent-${new Date().toISOString().replace(/[:.]/g, "-")}.json`;
    anchor.click();
    URL.revokeObjectURL(url);
  }

  useEffect(() => {
    void Promise.all([getCases(), getLeaderboard()])
      .then(([loadedCases, loadedLeaderboard]) => {
        startTransition(() => {
          setCases(loadedCases);
          setLeaderboard(loadedLeaderboard);
          setLeaderboardLabel("Seeded benchmark summary");
          setSelectedCase(loadedCases[0] ?? null);
          setQuestion(loadedCases[0]?.question ?? "");
        });
      })
      .catch((caught) => {
        setError(caught instanceof Error ? caught.message : "Failed to load app data.");
      });
  }, []);

  const stats = useMemo(
    () => [
      { label: "Models", value: String(leaderboard.length || 8), icon: Radar },
      { label: "Seeded cases", value: String(cases.length), icon: Telescope },
      { label: "Verification stages", value: "5", icon: CheckCircle2 },
      { label: "Risk domains", value: "6", icon: ShieldAlert }
    ],
    [cases.length, leaderboard.length]
  );

  async function handleVerify() {
    const trimmed = question.trim();
    if (!trimmed && !selectedCase) {
      setError("Enter a question or choose a case.");
      return;
    }

    setError(null);
    setIsLoading(true);
    setResult(null);
    setStreamLog([]);
    setActivePhase("querying_models");
    setCompletePhases([]);

    try {
      await streamVerification(
        {
          question: trimmed,
          case_id: selectedCase && trimmed === selectedCase.question ? selectedCase.id : undefined,
          deep_verify: true
        },
        {
          onEvent: (event) => {
            setStreamLog((current) => [...current, event]);
            if (event.phase) {
              setActivePhase(event.phase);
              const index = phaseOrder.indexOf(event.phase);
              setCompletePhases(phaseOrder.slice(0, index));
            }
          },
          onResult: (payload) => {
            setResult(payload);
            setActivePhase("verdict");
            setCompletePhases(phaseOrder);
          }
        }
      );
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : "Verification failed.");
    } finally {
      setIsLoading(false);
    }
  }

  return (
    <main className="relative min-h-screen overflow-x-hidden px-5 py-6 text-ink md:px-8 lg:px-10">
      <div className="paper-stage pointer-events-none fixed inset-0" />
      <div className="paper-grid pointer-events-none fixed inset-0" />
      <div className="mx-auto max-w-7xl relative z-10">
        <section className="overflow-hidden rounded-[2.5rem] border border-ink/10 bg-white/80 shadow-card backdrop-blur">
          <div className="grid gap-10 px-6 py-8 lg:grid-cols-[1.2fr_0.8fr] lg:px-10 lg:py-10">
            <div>
              <div className="inline-flex rounded-full border border-ink/10 bg-mist px-4 py-2 text-xs uppercase tracking-[0.22em] text-ink/55">
                TruthAgent
              </div>
              <h1 className="mt-5 max-w-3xl font-display text-5xl leading-[1.02] md:text-6xl">
                When models disagree, make them prove it.
              </h1>
              <p className="mt-5 max-w-2xl text-lg leading-8 text-ink/72">
                TruthAgent routes each factual question through a configurable roster of frontier and open-source
                models, extracts claims, compares conflicts, probes shaky answers, checks the live web, and returns a
                verdict with a full audit trail.
              </p>

              <div className="mt-8 grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
                {stats.map((item) => (
                  <div key={item.label} className="rounded-[1.6rem] border border-line bg-mist p-4">
                    <item.icon className="h-5 w-5" />
                    <div className="mt-4 text-xs uppercase tracking-[0.18em] text-ink/45">{item.label}</div>
                    <div className="mt-1 font-display text-3xl">{item.value}</div>
                  </div>
                ))}
              </div>
            </div>

            <div className="rounded-[2rem] border border-ink/10 bg-ink p-5 text-white">
              <div className="text-xs uppercase tracking-[0.22em] text-white/55">Run a verification</div>
              <textarea
                value={question}
                onChange={(event) => {
                  const nextQuestion = event.target.value;
                  setQuestion(nextQuestion);
                  if (selectedCase && nextQuestion !== selectedCase.question) {
                    setSelectedCase(null);
                  }
                }}
                placeholder="Ask a factual question, or pick a benchmark case below."
                className="mt-4 h-48 w-full resize-none rounded-[1.5rem] border border-white/10 bg-white/5 px-5 py-4 text-base leading-7 text-white outline-none transition focus:border-signal"
              />
              <div className="mt-4 flex flex-wrap gap-3 text-xs uppercase tracking-[0.18em] text-white/55">
                <span>Configurable multi-model orchestration</span>
                <span>Tavily web verification</span>
                <span>Semantic entropy scoring</span>
              </div>
              {leaderboard.length ? (
                <div className="mt-4 flex flex-wrap gap-2">
                  {leaderboard.slice(0, 8).map((entry) => (
                    <span
                      key={entry.model_key}
                      className="rounded-full border border-white/10 bg-white/6 px-3 py-1 text-[11px] uppercase tracking-[0.12em] text-white/70"
                    >
                      {entry.model_name}
                    </span>
                  ))}
                </div>
              ) : null}
              <button
                type="button"
                onClick={handleVerify}
                disabled={isLoading}
                className="mt-6 inline-flex items-center justify-center rounded-full bg-signal px-6 py-3 text-sm font-semibold text-white transition hover:translate-y-[-1px] disabled:cursor-not-allowed disabled:opacity-60"
              >
                {isLoading ? "Verifying..." : "Run TruthAgent"}
              </button>
              {error ? (
                <div className="mt-4 flex items-start gap-2 rounded-2xl border border-rose-400/40 bg-rose-500/10 px-4 py-3 text-sm text-rose-100">
                  <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
                  <span>{error}</span>
                </div>
              ) : null}
            </div>
          </div>
        </section>

        <section className="mt-6 grid gap-6">
          <PhaseStrip activePhase={activePhase} completePhases={completePhases} />

          <div className="grid items-start gap-6 lg:grid-cols-[0.95fr_1.05fr]">
            <section className="self-start rounded-[2rem] border border-ink/10 bg-white p-6 shadow-card">
              <div className="text-xs uppercase tracking-[0.24em] text-ink/50">Live feed</div>
              <div className="mt-5 space-y-3">
                {streamLog.length === 0 ? (
                  <div className="rounded-3xl border border-dashed border-line bg-mist px-4 py-5 text-sm text-ink/65">
                    Pick a benchmark case or enter your own question to watch the five-stage verification flow stream in.
                    <div className="mt-4 grid gap-3 sm:grid-cols-2">
                      <div className="rounded-2xl bg-white px-4 py-3">
                        <div className="text-[11px] uppercase tracking-[0.16em] text-ink/45">Streams first</div>
                        <div className="mt-2 text-sm leading-6 text-ink/72">
                          model fan-out, latency, token counts, and extracted claim totals
                        </div>
                      </div>
                      <div className="rounded-2xl bg-white px-4 py-3">
                        <div className="text-[11px] uppercase tracking-[0.16em] text-ink/45">Then shows</div>
                        <div className="mt-2 text-sm leading-6 text-ink/72">
                          conflicts, web evidence, Socratic probing, and the final verdict
                        </div>
                      </div>
                    </div>
                  </div>
                ) : (
                  streamLog.map((event, index) => (
                    <div key={`${event.message}-${index}`} className="rounded-3xl border border-line bg-mist px-4 py-4">
                      <div className="text-xs uppercase tracking-[0.18em] text-ink/45">
                        {event.phase?.replaceAll("_", " ") ?? event.type}
                      </div>
                      <div className="mt-2 text-sm leading-6">{event.message}</div>
                      {event.payload && Object.keys(event.payload).length ? (
                        <div className="mt-3 flex flex-wrap gap-2">
                          {Object.entries(event.payload)
                            .slice(0, 4)
                            .map(([key, value]) => (
                              <span
                                key={key}
                                className="rounded-full bg-white px-3 py-1 text-[11px] uppercase tracking-[0.14em] text-ink/55"
                              >
                                {key.replaceAll("_", " ")}: {Array.isArray(value) ? value.length : String(value)}
                              </span>
                            ))}
                        </div>
                      ) : null}
                    </div>
                  ))
                )}
              </div>
            </section>

            <CaseExplorer
              cases={cases}
              selectedCaseId={selectedCase?.id ?? null}
              onSelect={(item) => {
                setSelectedCase(item);
                setQuestion(item.question);
              }}
            />
          </div>
        </section>

        {result ? (
          <section className="mt-6 grid gap-6">
            <div className="flex justify-end">
              <button
                type="button"
                onClick={handleExportResult}
                className="inline-flex rounded-full border border-ink/15 bg-white px-4 py-2 text-xs font-semibold uppercase tracking-[0.16em] text-ink/65 transition hover:border-ink/30"
              >
                Export run JSON
              </button>
            </div>
            <VerdictCard verdict={result.verdict} />
            {result.case ? <CaseSummary item={result.case} /> : null}
            <ClaimsMatrix rows={result.consensus_matrix} responses={result.model_responses} />
            <ModelReports reports={result.model_reports} responses={result.model_responses} />
            <ArbitrationPanel arbitration={result.arbitration} />
            <AuditTrail steps={result.audit_trail} evidence={result.arbitration.web_evidence} />
          </section>
        ) : null}

        <section className="mt-6 grid items-start gap-6 pb-10 lg:grid-cols-[1.15fr_0.85fr]">
          <div className="grid gap-6">
            <BenchmarkRunner
              cases={cases}
              history={benchmarkHistory}
              onHistory={setBenchmarkHistory}
              onComplete={(payload: BenchmarkRunResult) => {
                setLeaderboard(payload.leaderboard);
                setLeaderboardLabel(
                  `Live benchmark: ${payload.cases_evaluated} case${payload.cases_evaluated === 1 ? "" : "s"}`
                );
              }}
            />
            <Leaderboard entries={leaderboard} subtitle={leaderboardLabel} />
          </div>

          <section className="sticky top-6 self-start rounded-[2rem] border border-ink/10 bg-white p-6 shadow-card">
            <div className="text-xs uppercase tracking-[0.24em] text-ink/50">What gets checked</div>
            <div className="mt-5 space-y-4">
              <div className="rounded-3xl border border-line bg-mist px-4 py-4">
                <div className="font-semibold">Metamorphic consistency</div>
                <p className="mt-2 text-sm leading-6 text-ink/70">
                  The same question is rephrased three ways to catch answers that wobble under paraphrase pressure.
                </p>
              </div>
              <div className="rounded-3xl border border-line bg-mist px-4 py-4">
                <div className="font-semibold">Socratic follow-ups</div>
                <p className="mt-2 text-sm leading-6 text-ink/70">
                  Conflicting models are asked for sources and downstream implications so unsupported claims expose themselves.
                </p>
              </div>
              <div className="rounded-3xl border border-line bg-mist px-4 py-4">
                <div className="font-semibold">Live web evidence</div>
                <p className="mt-2 text-sm leading-6 text-ink/70">
                  Tavily search results are attached to contested claims so the final verdict is traceable.
                </p>
              </div>
              <div className="rounded-3xl border border-line bg-white px-4 py-4">
                <div className="text-xs uppercase tracking-[0.16em] text-ink/45">Why this matters</div>
                <p className="mt-2 text-sm leading-6 text-ink/70">
                  The system is designed to reward consistency under pressure, not just agreement at first glance.
                </p>
              </div>
            </div>
          </section>
        </section>
      </div>
    </main>
  );
}
