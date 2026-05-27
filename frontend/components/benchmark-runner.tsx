"use client";

import { useEffect, useMemo, useRef, useState } from "react";

import { getBenchmarkArtifact, getBenchmarkHistory, streamBenchmark } from "@/lib/api";
import {
  BenchmarkCaseSummary,
  BenchmarkRunArtifact,
  BenchmarkRunRecord,
  BenchmarkRunResult,
  BenchmarkStreamEvent,
  HallucinationCase
} from "@/lib/types";

export function BenchmarkRunner({
  cases,
  onComplete,
  history,
  onHistory
}: {
  cases: HallucinationCase[];
  onComplete: (result: BenchmarkRunResult) => void;
  history: BenchmarkRunRecord[];
  onHistory: (history: BenchmarkRunRecord[]) => void;
}) {
  const [domain, setDomain] = useState("ALL");
  const [limit, setLimit] = useState("20");
  const [deepVerify, setDeepVerify] = useState(false);
  const [isRunning, setIsRunning] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [summary, setSummary] = useState<BenchmarkRunResult | null>(null);
  const [events, setEvents] = useState<BenchmarkStreamEvent[]>([]);
  const [progress, setProgress] = useState<{ completed: number; total: number } | null>(null);
  const [selectedCase, setSelectedCase] = useState<BenchmarkCaseSummary | null>(null);
  const [artifact, setArtifact] = useState<BenchmarkRunArtifact | null>(null);
  const artifactRequestRef = useRef(0);

  const domains = useMemo(
    () => ["ALL", ...Array.from(new Set(cases.map((item) => item.domain)))],
    [cases]
  );

  useEffect(() => {
    if (history.length === 0) {
      void getBenchmarkHistory().then(onHistory).catch(() => undefined);
    }
  }, [history.length, onHistory]);

  async function loadArtifact(runId: string) {
    const requestId = artifactRequestRef.current + 1;
    artifactRequestRef.current = requestId;
    setArtifact(null);
    try {
      const payload = await getBenchmarkArtifact(runId);
      if (artifactRequestRef.current === requestId) {
        setArtifact(payload);
      }
    } catch {
      if (artifactRequestRef.current === requestId) {
        setArtifact(null);
      }
    }
  }

  async function handleRun() {
    setIsRunning(true);
    setError(null);
    setEvents([]);
    setProgress(null);
    setArtifact(null);
    try {
      await streamBenchmark(
        {
          domain: domain === "ALL" ? undefined : domain,
          limit: Number(limit),
          deep_verify: deepVerify,
          concurrency: 3
        },
        {
          onEvent: (event) => {
            setEvents((current) => [...current.slice(-7), event]);
            if (event.type === "progress") {
              setProgress({
                completed: Number(event.payload.completed ?? 0),
                total: Number(event.payload.total ?? 0)
              });
            }
          },
          onResult: (record) => {
            setSummary(record.result);
            setSelectedCase(record.result.case_summaries[0] ?? null);
            void loadArtifact(record.id);
            onComplete(record.result);
            onHistory([record, ...history.filter((item) => item.id !== record.id)].slice(0, 12));
          }
        }
      );
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : "Benchmark run failed.");
    } finally {
      setIsRunning(false);
    }
  }

  return (
    <section className="rounded-[2rem] border border-ink/10 bg-white p-6 shadow-card">
      <div className="flex items-center justify-between gap-4">
        <div>
          <div className="text-xs uppercase tracking-[0.24em] text-ink/50">Live benchmark</div>
          <h3 className="mt-2 font-display text-2xl">Recompute the leaderboard from real runs</h3>
        </div>
      </div>

      <div className="mt-6 grid gap-3 md:grid-cols-4">
        <select
          value={domain}
          onChange={(event) => setDomain(event.target.value)}
          className="rounded-full border border-line bg-mist px-4 py-3 text-sm outline-none"
        >
          {domains.map((item) => (
            <option key={item} value={item}>
              {item}
            </option>
          ))}
        </select>
        <select
          value={limit}
          onChange={(event) => setLimit(event.target.value)}
          className="rounded-full border border-line bg-mist px-4 py-3 text-sm outline-none"
        >
          {["10", "20", "50", "100"].map((item) => (
            <option key={item} value={item}>
              {item} cases
            </option>
          ))}
        </select>
        <label className="flex items-center justify-center gap-2 rounded-full border border-line bg-mist px-4 py-3 text-sm">
          <input
            type="checkbox"
            checked={deepVerify}
            onChange={(event) => setDeepVerify(event.target.checked)}
          />
          Deep verify
        </label>
        <button
          type="button"
          onClick={handleRun}
          disabled={isRunning}
          className="rounded-full bg-signal px-5 py-3 text-sm font-semibold text-white transition disabled:opacity-60"
        >
          {isRunning ? "Running benchmark..." : "Run benchmark"}
        </button>
      </div>

      {error ? <div className="mt-4 text-sm text-rose-700">{error}</div> : null}

      {progress ? (
        <div className="mt-4 rounded-3xl bg-mist px-4 py-4 text-sm text-ink/75">
          {progress.completed} / {progress.total} cases processed
        </div>
      ) : null}

      {events.length ? (
        <div className="mt-4 space-y-2">
          {events.map((event, index) => (
            <div key={`${event.type}-${index}-${event.message}`} className="rounded-3xl bg-mist px-4 py-3 text-sm text-ink/70">
              {event.message}
            </div>
          ))}
        </div>
      ) : null}

      {summary ? (
        <div className="mt-6 grid gap-4 lg:grid-cols-[0.8fr_1.2fr]">
          <div className="rounded-3xl bg-mist p-4">
            <div className="text-xs uppercase tracking-[0.16em] text-ink/45">Run summary</div>
            <div className="mt-3 grid gap-3 sm:grid-cols-2">
              <div>
                <div className="text-xs uppercase tracking-[0.14em] text-ink/45">Cases</div>
                <div className="mt-1 text-2xl font-display">{summary.cases_evaluated}</div>
              </div>
              <div>
                <div className="text-xs uppercase tracking-[0.14em] text-ink/45">Avg confidence</div>
                <div className="mt-1 text-2xl font-display">{summary.avg_confidence}%</div>
              </div>
            </div>
            <div className="mt-4 flex flex-wrap gap-2">
              {Object.entries(summary.verdict_breakdown).map(([key, value]) => (
                <span key={key} className="rounded-full bg-white px-3 py-1 text-xs uppercase tracking-[0.14em] text-ink/55">
                  {key.replaceAll("_", " ")}: {value}
                </span>
              ))}
            </div>
          </div>
          <div className="rounded-3xl border border-line bg-mist p-4">
            <div className="text-xs uppercase tracking-[0.16em] text-ink/45">Domain breakdown</div>
            <div className="mt-3 space-y-3">
              {summary.domain_breakdown.map((item) => (
                <div key={item.domain} className="rounded-3xl bg-white px-4 py-3 text-sm">
                  <div className="font-semibold">{item.domain}</div>
                  <div className="mt-2 flex flex-wrap gap-2 text-xs uppercase tracking-[0.14em] text-ink/55">
                    <span>cases: {item.cases_evaluated}</span>
                    <span>verified: {item.verified}</span>
                    <span>hallucinations: {item.hallucination_detected}</span>
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      ) : null}

      {summary?.case_summaries.length ? (
        <div className="mt-6 grid gap-4 lg:grid-cols-[0.9fr_1.1fr]">
          <div className="rounded-3xl border border-line bg-mist p-4">
            <div className="text-xs uppercase tracking-[0.16em] text-ink/45">Per-case drilldown</div>
            <div className="mt-3 max-h-[28rem] space-y-3 overflow-auto pr-1">
              {summary.case_summaries.map((item) => (
                <button
                  type="button"
                  key={item.case_id}
                  onClick={() => setSelectedCase(item)}
                  className="block w-full rounded-3xl bg-white px-4 py-3 text-left transition hover:-translate-y-0.5"
                >
                  <div className="flex items-center justify-between gap-3">
                    <div className="text-xs uppercase tracking-[0.14em] text-ink/45">{item.domain}</div>
                    <div className="text-xs uppercase tracking-[0.14em] text-ink/45">{item.verdict.replaceAll("_", " ")}</div>
                  </div>
                  <div className="mt-2 font-semibold leading-6">{item.question}</div>
                </button>
              ))}
            </div>
          </div>
          <div className="rounded-3xl border border-line bg-mist p-4">
            <div className="text-xs uppercase tracking-[0.16em] text-ink/45">Selected case</div>
            {selectedCase ? (
              <div className="mt-3 rounded-3xl bg-white px-4 py-4">
                <div className="flex items-center justify-between gap-3">
                  <div className="text-xs uppercase tracking-[0.14em] text-ink/45">{selectedCase.domain}</div>
                  <div className="text-xs uppercase tracking-[0.14em] text-ink/45">{selectedCase.confidence}% confidence</div>
                </div>
                <div className="mt-3 font-semibold leading-7">{selectedCase.question}</div>
                <div className="mt-4 rounded-3xl bg-mist px-4 py-4">
                  <div className="text-xs uppercase tracking-[0.14em] text-ink/45">Verdict</div>
                  <div className="mt-2 text-sm font-semibold">{selectedCase.verdict.replaceAll("_", " ")}</div>
                  <p className="mt-3 text-sm leading-7 text-ink/75">{selectedCase.answer}</p>
                </div>
                {selectedCase.harm_level ? (
                  <div className="mt-4 text-xs uppercase tracking-[0.14em] text-ink/45">
                    Harm level: {selectedCase.harm_level}
                  </div>
                ) : null}

                {artifact ? (
                  (() => {
                    const detail = artifact.verifications.find(
                      (item) => item.case?.id === selectedCase.case_id
                    );
                    if (!detail) {
                      return null;
                    }
                    return (
                      <div className="mt-5 grid gap-4">
                        <div className="rounded-3xl bg-mist px-4 py-4">
                          <div className="text-xs uppercase tracking-[0.14em] text-ink/45">Reasoning summary</div>
                          <p className="mt-2 text-sm leading-7 text-ink/75">{detail.verdict.reasoning_summary}</p>
                        </div>
                        <div className="rounded-3xl bg-mist px-4 py-4">
                          <div className="text-xs uppercase tracking-[0.14em] text-ink/45">Model calls</div>
                          <div className="mt-3 flex flex-wrap gap-2">
                            {detail.model_reports.map((report) => (
                              <span
                                key={report.model_key}
                                className="rounded-full bg-white px-3 py-1 text-xs uppercase tracking-[0.14em] text-ink/55"
                              >
                                {report.model_name}: {report.verdict.replaceAll("_", " ")}
                              </span>
                            ))}
                          </div>
                        </div>
                        <div className="rounded-3xl bg-mist px-4 py-4">
                          <div className="text-xs uppercase tracking-[0.14em] text-ink/45">Audit trail</div>
                          <div className="mt-3 space-y-2">
                            {detail.audit_trail.slice(0, 4).map((step) => (
                              <div key={`${step.timestamp}-${step.title}`} className="rounded-2xl bg-white px-3 py-3 text-sm text-ink/75">
                                <div className="font-semibold text-ink">{step.title}</div>
                                <div className="mt-1">{step.detail}</div>
                              </div>
                            ))}
                          </div>
                        </div>
                      </div>
                    );
                  })()
                ) : null}
              </div>
            ) : (
              <div className="mt-3 rounded-3xl bg-white px-4 py-5 text-sm text-ink/65">
                Choose a case from the list to inspect its verdict and answer.
              </div>
            )}
          </div>
        </div>
      ) : null}

      {history.length ? (
        <div className="mt-6 rounded-3xl border border-line bg-mist p-4">
          <div className="text-xs uppercase tracking-[0.16em] text-ink/45">Recent benchmark history</div>
          <div className="mt-3 space-y-3">
            {history.slice(0, 5).map((item) => (
              <button
                type="button"
                key={item.id}
                onClick={() => {
                  setSummary(item.result);
                  setSelectedCase(item.result.case_summaries[0] ?? null);
                  void loadArtifact(item.id);
                  onComplete(item.result);
                }}
                className="block w-full rounded-3xl bg-white px-4 py-3 text-left text-sm transition hover:-translate-y-0.5"
              >
                <div className="font-semibold">{item.request.domain ?? "ALL DOMAINS"}</div>
                <div className="mt-1 text-xs uppercase tracking-[0.14em] text-ink/50">
                  {item.result.cases_evaluated} cases • avg confidence {item.result.avg_confidence}%
                </div>
              </button>
            ))}
          </div>
        </div>
      ) : null}
    </section>
  );
}
