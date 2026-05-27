"use client";

import { cn, titleize } from "@/lib/utils";
import { PhaseName } from "@/lib/types";

const ORDER: PhaseName[] = [
  "querying_models",
  "extracting_claims",
  "cross_checking",
  "deep_verification",
  "verdict"
];

export function PhaseStrip({
  activePhase,
  completePhases
}: {
  activePhase: PhaseName | null;
  completePhases: PhaseName[];
}) {
  return (
    <div className="grid gap-3 md:grid-cols-5">
      {ORDER.map((phase, index) => {
        const complete = completePhases.includes(phase);
        const active = phase === activePhase;
        return (
          <div
            key={phase}
            className={cn(
              "rounded-3xl border px-4 py-4 transition-all",
              complete && "border-proof bg-proof/10",
              active && "border-signal bg-signal/10 shadow-card",
              !complete && !active && "border-line bg-white/55"
            )}
          >
            <div className="text-xs uppercase tracking-[0.2em] text-ink/50">Phase {index + 1}</div>
            <div className="mt-2 font-display text-lg">{titleize(phase)}</div>
          </div>
        );
      })}
    </div>
  );
}
