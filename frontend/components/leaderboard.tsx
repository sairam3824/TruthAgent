"use client";

import { LeaderboardEntry } from "@/lib/types";
import { formatPercent } from "@/lib/utils";

export function Leaderboard({
  entries,
  subtitle = "Seeded benchmark summary"
}: {
  entries: LeaderboardEntry[];
  subtitle?: string;
}) {
  return (
    <section className="rounded-[2rem] border border-ink/10 bg-white p-6 shadow-card">
      <div className="flex flex-col gap-3 lg:flex-row lg:items-start lg:justify-between">
        <div className="max-w-2xl">
          <div className="text-xs uppercase tracking-[0.24em] text-ink/50">Leaderboard</div>
          <h3 className="mt-2 font-display text-2xl">Who hallucinates least on the benchmark</h3>
        </div>
        <div className="text-sm text-ink/55 lg:pt-4">{subtitle}</div>
      </div>
      <div className="mt-6 space-y-4">
        {entries.map((entry, index) => (
          <div key={entry.model_key} className="rounded-3xl border border-line bg-mist px-5 py-4">
            <div className="grid gap-4 xl:grid-cols-[minmax(0,1.25fr)_repeat(3,minmax(120px,1fr))] xl:items-center">
              <div className="min-w-0">
                <div className="text-xs uppercase tracking-[0.18em] text-ink/45">Rank {index + 1}</div>
                <div className="mt-2 font-display text-xl leading-tight">{entry.model_name}</div>
              </div>
              <div>
                <div className="text-xs uppercase tracking-[0.15em] text-ink/45">Hallucination rate</div>
                <div className="mt-1 text-lg font-semibold text-rose-700">{formatPercent(entry.hallucination_rate)}</div>
              </div>
              <div>
                <div className="text-xs uppercase tracking-[0.15em] text-ink/45">Verified rate</div>
                <div className="mt-1 text-lg font-semibold text-proof">{formatPercent(entry.verified_rate)}</div>
              </div>
              <div>
                <div className="text-xs uppercase tracking-[0.15em] text-ink/45">Avg latency</div>
                <div className="mt-1 text-lg font-semibold">{entry.avg_latency_ms} ms</div>
              </div>
            </div>
          </div>
        ))}
      </div>
    </section>
  );
}
