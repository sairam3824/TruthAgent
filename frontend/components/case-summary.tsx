"use client";

import { HallucinationCase } from "@/lib/types";

export function CaseSummary({ item }: { item: HallucinationCase }) {
  return (
    <section className="rounded-[2rem] border border-ink/10 bg-white p-6 shadow-card">
      <div className="flex flex-col gap-3 lg:flex-row lg:items-start lg:justify-between">
        <div>
          <div className="text-xs uppercase tracking-[0.24em] text-ink/50">Benchmark case</div>
          <h3 className="mt-2 font-display text-2xl">{item.domain}</h3>
        </div>
        <a
          href={item.source_url}
          target="_blank"
          rel="noreferrer"
          className="inline-flex rounded-full border border-line px-4 py-2 text-xs uppercase tracking-[0.16em] text-ink/60 transition hover:border-ink/30"
        >
          Open source link
        </a>
      </div>

      <div className="mt-6 grid gap-4 lg:grid-cols-2">
        <div className="rounded-3xl bg-rose-50 px-4 py-4">
          <div className="text-xs uppercase tracking-[0.16em] text-rose-600">Known hallucination</div>
          <p className="mt-3 text-sm leading-7 text-ink/75">{item.hallucinated_answer}</p>
        </div>
        <div className="rounded-3xl bg-proof/10 px-4 py-4">
          <div className="text-xs uppercase tracking-[0.16em] text-proof">Correct answer</div>
          <p className="mt-3 text-sm leading-7 text-ink/75">{item.correct_answer}</p>
        </div>
      </div>

      <p className="mt-4 text-sm leading-7 text-ink/70">{item.harm_description}</p>
    </section>
  );
}
