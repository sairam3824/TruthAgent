"use client";

import { VerificationStep, WebEvidence } from "@/lib/types";

export function AuditTrail({
  steps,
  evidence
}: {
  steps: VerificationStep[];
  evidence: WebEvidence[];
}) {
  return (
    <section className="rounded-[2rem] border border-ink/10 bg-white p-6 shadow-card">
      <div className="grid gap-8 lg:grid-cols-[1.15fr_0.85fr]">
        <div>
          <div className="text-xs uppercase tracking-[0.24em] text-ink/50">Audit trail</div>
          <div className="mt-4 space-y-4">
            {steps.map((step) => (
              <div key={`${step.timestamp}-${step.title}`} className="rounded-3xl border border-line bg-mist px-4 py-4">
                <div className="text-xs uppercase tracking-[0.2em] text-ink/45">{step.phase.replaceAll("_", " ")}</div>
                <div className="mt-2 font-semibold">{step.title}</div>
                <p className="mt-1 text-sm leading-6 text-ink/70">{step.detail}</p>
              </div>
            ))}
          </div>
        </div>
        <div>
          <div className="text-xs uppercase tracking-[0.24em] text-ink/50">Web evidence</div>
          <div className="mt-4 space-y-4">
            {evidence.length ? (
              evidence.map((item, index) => (
                <a
                  key={`${item.claim_text}-${index}`}
                  href={item.source_url || "#"}
                  target="_blank"
                  rel="noreferrer"
                  className="block rounded-3xl border border-line bg-white px-4 py-4 transition hover:-translate-y-0.5 hover:shadow-card"
                >
                  <div className="text-xs uppercase tracking-[0.18em] text-ink/45">{item.verdict}</div>
                  <div className="mt-2 font-semibold">{item.source_title || "No source returned"}</div>
                  <p className="mt-2 text-sm leading-6 text-ink/70">{item.snippet}</p>
                </a>
              ))
            ) : (
              <div className="rounded-3xl border border-dashed border-line bg-white px-4 py-5 text-sm leading-6 text-ink/65">
                No live web evidence was attached to this run.
              </div>
            )}
          </div>
        </div>
      </div>
    </section>
  );
}
