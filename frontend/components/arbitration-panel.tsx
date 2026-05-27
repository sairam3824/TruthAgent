"use client";

import { ArbitrationResult } from "@/lib/types";

export function ArbitrationPanel({ arbitration }: { arbitration: ArbitrationResult }) {
  return (
    <section className="rounded-[2rem] border border-ink/10 bg-white p-6 shadow-card">
      <div className="flex items-center justify-between gap-4">
        <div>
          <div className="text-xs uppercase tracking-[0.24em] text-ink/50">Arbitrator lab</div>
          <h3 className="mt-2 font-display text-2xl">Conflict stress tests and uncertainty signals</h3>
        </div>
      </div>

      <div className="mt-6 grid gap-6 lg:grid-cols-[0.8fr_1.2fr]">
        <div className="space-y-4">
          <div className="rounded-3xl border border-line bg-mist px-4 py-4">
            <div className="text-xs uppercase tracking-[0.16em] text-ink/45">Metamorphic consistency</div>
            <div className="mt-3 space-y-2">
              {Object.entries(arbitration.metamorphic_consistency).length ? (
                Object.entries(arbitration.metamorphic_consistency).map(([model, score]) => (
                  <div key={model} className="flex items-center justify-between text-sm">
                    <span className="uppercase tracking-[0.14em] text-ink/55">{model}</span>
                    <span className="font-semibold text-ink">{Math.round(score * 100)}%</span>
                  </div>
                ))
              ) : (
                <p className="text-sm leading-6 text-ink/70">No conflicting models needed paraphrase retesting.</p>
              )}
            </div>
          </div>

          <div className="rounded-3xl border border-line bg-mist px-4 py-4">
            <div className="text-xs uppercase tracking-[0.16em] text-ink/45">Semantic entropy</div>
            <div className="mt-3 space-y-2">
              {arbitration.entropy_results.map((item) => (
                <div key={item.model_key} className="flex items-center justify-between text-sm">
                  <span className="uppercase tracking-[0.14em] text-ink/55">{item.model_key}</span>
                  <span className="font-semibold text-ink">{Math.round(item.score * 100)}%</span>
                </div>
              ))}
            </div>
          </div>

          <div className="rounded-3xl border border-line bg-mist px-4 py-4">
            <div className="text-xs uppercase tracking-[0.16em] text-ink/45">Fake citation flags</div>
            <div className="mt-3 space-y-2 text-sm leading-6 text-ink/75">
              {arbitration.fake_citation_flags.length ? (
                arbitration.fake_citation_flags.map((item) => <p key={item}>{item}</p>)
              ) : (
                <p>No suspicious citation references were flagged.</p>
              )}
            </div>
          </div>
        </div>

        <div className="rounded-3xl border border-line bg-mist p-4">
          <div className="text-xs uppercase tracking-[0.16em] text-ink/45">Socratic probes</div>
          <div className="mt-4 space-y-4">
            {arbitration.socratic_results.length ? (
              arbitration.socratic_results.map((probe, index) => (
                <div key={`${probe.model_key}-${index}`} className="rounded-3xl bg-white px-4 py-4">
                  <div className="flex items-center justify-between gap-4">
                    <div className="text-sm font-semibold">{probe.model_key}</div>
                    <div className="text-xs uppercase tracking-[0.15em] text-ink/45">{probe.consistency}</div>
                  </div>
                  <p className="mt-3 text-sm leading-6 text-ink/75">{probe.claim_text}</p>
                  <p className="mt-3 text-sm leading-6 text-ink/65">
                    <span className="font-semibold text-ink">Source:</span> {probe.source_answer}
                  </p>
                  <p className="mt-2 text-sm leading-6 text-ink/65">
                    <span className="font-semibold text-ink">Implication:</span> {probe.implication_answer}
                  </p>
                </div>
              ))
            ) : (
              <div className="rounded-3xl bg-white px-4 py-5 text-sm leading-6 text-ink/70">
                No Socratic probes were needed because the response set did not produce meaningful conflicts.
              </div>
            )}
          </div>
        </div>
      </div>
    </section>
  );
}
