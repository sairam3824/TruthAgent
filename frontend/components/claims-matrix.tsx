"use client";

import { ConsensusRow, ModelResponse } from "@/lib/types";
import { cn } from "@/lib/utils";

function cellTone(status: "agree" | "disagree" | "absent") {
  if (status === "agree") return "bg-proof/15 text-proof";
  if (status === "disagree") return "bg-rose-100 text-rose-700";
  return "bg-ink/5 text-ink/35";
}

export function ClaimsMatrix({
  rows,
  responses
}: {
  rows: ConsensusRow[];
  responses: ModelResponse[];
}) {
  const modelHeaders = responses.map((response) => ({
    key: response.model_key,
    label: response.model_name,
  }));

  return (
    <section className="rounded-[2rem] border border-ink/10 bg-white p-6 shadow-card">
      <div className="flex flex-col gap-3 lg:flex-row lg:items-start lg:justify-between">
        <div>
          <div className="text-xs uppercase tracking-[0.24em] text-ink/50">Claim matrix</div>
          <h3 className="mt-2 font-display text-2xl">Where the models split</h3>
        </div>
        <div className="text-sm text-ink/55">{rows.length} clustered claims</div>
      </div>

      <div className="mt-6 overflow-x-auto">
        <table className="min-w-[960px] border-separate border-spacing-y-3">
          <thead>
            <tr className="text-left text-xs uppercase tracking-[0.2em] text-ink/45">
              <th className="pb-2 pr-4">Claim</th>
              <th className="pb-2 pr-4">Type</th>
              <th className="pb-2 pr-4">Consensus</th>
              {modelHeaders.map((model, index) => (
                <th key={model.key} className={cn("pb-2 pr-4", index === modelHeaders.length - 1 && "pr-0")}>
                  {model.label}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {rows.map((row) => (
              <tr key={`${row.canonical_claim}-${row.claim_type}`}>
                <td className="min-w-[280px] rounded-l-3xl border border-r-0 border-line bg-mist px-4 py-4 text-sm leading-6">
                  {row.canonical_claim}
                </td>
                <td className="border border-r-0 border-line bg-white px-4 py-4 text-xs uppercase tracking-[0.15em] text-ink/55">
                  {row.claim_type}
                </td>
                <td className="border border-r-0 border-line bg-white px-4 py-4">
                  <span
                    className={cn(
                      "rounded-full px-3 py-1 text-xs font-semibold",
                      row.label === "AGREEMENT" && "bg-proof/15 text-proof",
                      row.label === "CONFLICT" && "bg-rose-100 text-rose-700",
                      row.label === "UNIQUE" && "bg-amber-100 text-amber-700"
                    )}
                  >
                    {row.label}
                  </span>
                </td>
                {row.cells.map((cell, index) => (
                  <td
                    key={`${row.canonical_claim}-${cell.model_key}`}
                    className={cn(
                      "border border-r-0 border-line bg-white px-3 py-4 text-center text-xs font-semibold uppercase tracking-[0.16em]",
                      index === row.cells.length - 1 && "rounded-r-3xl border-r",
                      cellTone(cell.status)
                    )}
                  >
                    {cell.status}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  );
}
