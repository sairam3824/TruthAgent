"use client";

import { FinalVerdict } from "@/lib/types";
import { cn } from "@/lib/utils";

const colorMap = {
  VERIFIED: "border-proof bg-proof/10 text-proof",
  LIKELY_CORRECT: "border-signal bg-signal/10 text-signal",
  UNCERTAIN: "border-amber-500 bg-amber-50 text-amber-700",
  HALLUCINATION_DETECTED: "border-rose-600 bg-rose-50 text-rose-700"
} as const;

export function VerdictCard({ verdict }: { verdict: FinalVerdict }) {
  return (
    <section className="rounded-[2rem] border border-ink/10 bg-white p-6 shadow-card">
      <div className="flex flex-col gap-4 md:flex-row md:items-end md:justify-between">
        <div>
          <div className="text-xs uppercase tracking-[0.24em] text-ink/50">Truth verdict</div>
          <div className={cn("mt-3 inline-flex rounded-full border px-4 py-2 text-sm font-semibold", colorMap[verdict.label])}>
            {verdict.label.replaceAll("_", " ")}
          </div>
        </div>
        <div className="text-right">
          <div className="text-sm text-ink/55">Confidence</div>
          <div className="font-display text-5xl">{verdict.confidence}%</div>
        </div>
      </div>

      <div className="mt-6 grid gap-4 lg:grid-cols-[1.4fr_1fr]">
        <div className="rounded-3xl bg-mist p-5">
          <div className="text-sm uppercase tracking-[0.2em] text-ink/45">Best supported answer</div>
          <p className="mt-3 text-lg leading-8 text-ink">{verdict.answer}</p>
        </div>
        <div className="rounded-3xl border border-line p-5">
          <div className="text-sm uppercase tracking-[0.2em] text-ink/45">Why</div>
          <p className="mt-3 text-sm leading-7 text-ink/75">{verdict.reasoning_summary}</p>
        </div>
      </div>
    </section>
  );
}
