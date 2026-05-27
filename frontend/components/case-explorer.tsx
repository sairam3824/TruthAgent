"use client";

import { useDeferredValue, useMemo, useState } from "react";

import { HallucinationCase } from "@/lib/types";
import { cn } from "@/lib/utils";

export function CaseExplorer({
  cases,
  selectedCaseId,
  onSelect
}: {
  cases: HallucinationCase[];
  selectedCaseId: string | null;
  onSelect: (item: HallucinationCase) => void;
}) {
  const [search, setSearch] = useState("");
  const [domain, setDomain] = useState("ALL");
  const deferredSearch = useDeferredValue(search);

  const domains = useMemo(
    () => ["ALL", ...Array.from(new Set(cases.map((item) => item.domain)))],
    [cases]
  );

  const filtered = useMemo(() => {
    const query = deferredSearch.toLowerCase().trim();
    return cases.filter((item) => {
      const matchesDomain = domain === "ALL" || item.domain === domain;
      const haystack = `${item.question} ${item.correct_answer} ${item.hallucinated_answer}`.toLowerCase();
      const matchesSearch = !query || haystack.includes(query);
      return matchesDomain && matchesSearch;
    });
  }, [cases, deferredSearch, domain]);

  return (
    <section className="rounded-[2rem] border border-ink/10 bg-white p-6 shadow-card">
      <div className="grid gap-5 xl:grid-cols-[minmax(0,0.9fr)_minmax(320px,0.75fr)] xl:items-start">
        <div className="max-w-xl">
          <div className="text-xs uppercase tracking-[0.24em] text-ink/50">Case explorer</div>
          <h3 className="mt-2 max-w-sm font-display text-[2.15rem] leading-[1.05]">
            {cases.length} seeded hallucination benchmarks
          </h3>
          <p className="mt-3 max-w-lg text-sm leading-6 text-ink/62">
            Search the benchmark library, filter by domain, and click any case to route it through the live verification pipeline.
          </p>
        </div>
        <div className="grid gap-3 sm:grid-cols-[minmax(0,1fr)_180px] xl:justify-self-end xl:w-full">
          <input
            value={search}
            onChange={(event) => setSearch(event.target.value)}
            placeholder="Search questions, answers, myths"
            className="w-full rounded-full border border-line bg-mist px-4 py-3 text-sm outline-none transition focus:border-signal"
          />
          <select
            value={domain}
            onChange={(event) => setDomain(event.target.value)}
            className="w-full rounded-full border border-line bg-mist px-4 py-3 text-sm outline-none transition focus:border-signal"
          >
            {domains.map((item) => (
              <option key={item} value={item}>
                {item}
              </option>
            ))}
          </select>
        </div>
      </div>

      <div className="mt-6 grid auto-rows-fr gap-4 md:grid-cols-2 2xl:grid-cols-3">
        {filtered.slice(0, 12).map((item) => {
          const selected = item.id === selectedCaseId;
          return (
            <button
              type="button"
              key={item.id}
              onClick={() => onSelect(item)}
              className={cn(
                "h-full rounded-[1.6rem] border p-5 text-left transition",
                selected
                  ? "border-signal bg-signal/10 shadow-card"
                  : "border-line bg-mist hover:-translate-y-0.5 hover:border-ink/30"
              )}
            >
              <div className="flex items-center justify-between gap-3">
                <span className="text-xs uppercase tracking-[0.18em] text-ink/50">{item.domain}</span>
                <span className="rounded-full bg-white px-3 py-1 text-xs uppercase tracking-[0.15em] text-ink/50">
                  {item.harm_level}
                </span>
              </div>
              <div className="mt-4 min-h-[8.5rem] text-[1.15rem] font-semibold leading-8 tracking-[-0.02em] [display:-webkit-box] overflow-hidden [-webkit-box-orient:vertical] [-webkit-line-clamp:4]">
                {item.question}
              </div>
              <p className="mt-3 text-sm leading-7 text-ink/70 [display:-webkit-box] overflow-hidden [-webkit-box-orient:vertical] [-webkit-line-clamp:4]">
                {item.harm_description}
              </p>
            </button>
          );
        })}
      </div>
    </section>
  );
}
