"use client";

import { ModelReport, ModelResponse } from "@/lib/types";
import { cn } from "@/lib/utils";

const verdictTone = {
  aligned: "bg-proof/15 text-proof",
  mixed: "bg-amber-100 text-amber-700",
  likely_hallucinated: "bg-rose-100 text-rose-700",
  insufficient_evidence: "bg-ink/10 text-ink/60"
} as const;

export function ModelReports({
  reports,
  responses
}: {
  reports: ModelReport[];
  responses: ModelResponse[];
}) {
  const responseByModel = new Map(responses.map((response) => [response.model_key, response]));

  return (
    <section className="rounded-[2rem] border border-ink/10 bg-white p-6 shadow-card">
      <div className="flex items-center justify-between gap-4">
        <div>
          <div className="text-xs uppercase tracking-[0.24em] text-ink/50">Per-model report</div>
          <h3 className="mt-2 font-display text-2xl">What each model got right or wrong</h3>
        </div>
      </div>

      <div className="mt-6 grid gap-4 xl:grid-cols-2">
        {reports.map((report) => {
          const response = responseByModel.get(report.model_key);
          return (
            <article key={report.model_key} className="rounded-[1.8rem] border border-line bg-mist p-5">
              <div className="flex flex-col gap-3 lg:flex-row lg:items-start lg:justify-between">
                <div>
                  <div className="text-xs uppercase tracking-[0.18em] text-ink/45">{report.model_name}</div>
                  <div className="mt-2 text-sm text-ink/60">{response?.provider}</div>
                </div>
                <div
                  className={cn(
                    "inline-flex rounded-full px-3 py-1 text-xs font-semibold uppercase tracking-[0.15em]",
                    verdictTone[report.verdict]
                  )}
                >
                  {report.verdict.replaceAll("_", " ")}
                </div>
              </div>

              <div className="mt-5 grid gap-4 lg:grid-cols-2">
                <div className="rounded-3xl bg-white px-4 py-4">
                  <div className="text-xs uppercase tracking-[0.16em] text-ink/45">Strengths</div>
                  <div className="mt-2 space-y-2 text-sm leading-6 text-ink/75">
                    {report.strengths.length ? report.strengths.map((item) => <p key={item}>{item}</p>) : <p>No strong signals recorded.</p>}
                  </div>
                </div>
                <div className="rounded-3xl bg-white px-4 py-4">
                  <div className="text-xs uppercase tracking-[0.16em] text-ink/45">Issues</div>
                  <div className="mt-2 space-y-2 text-sm leading-6 text-ink/75">
                    {report.issues.length ? report.issues.map((item) => <p key={item}>{item}</p>) : <p>No material issues surfaced.</p>}
                  </div>
                </div>
              </div>

              <div className="mt-4 rounded-3xl border border-line bg-white px-4 py-4">
                <div className="text-xs uppercase tracking-[0.16em] text-ink/45">Raw model answer</div>
                <p className="mt-3 text-sm leading-7 text-ink/75">{response?.response_text ?? "No response captured."}</p>
              </div>

              <div className="mt-4 flex flex-wrap gap-2">
                {(report.evidence.length ? report.evidence : ["No telemetry recorded."]).map((item) => (
                  <span key={item} className="rounded-full bg-white px-3 py-1 text-xs uppercase tracking-[0.14em] text-ink/55">
                    {item}
                  </span>
                ))}
              </div>
            </article>
          );
        })}
      </div>
    </section>
  );
}
