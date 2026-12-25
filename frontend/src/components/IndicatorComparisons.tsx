"use client";

import Link from "next/link";

import { useIndicatorComparisons } from "@/lib/api/queries";

/** Links to the predefined comparisons that include this indicator (Spec.md COMP-1). */
export function IndicatorComparisons({ indicatorId }: { indicatorId: string }) {
  const { data } = useIndicatorComparisons(indicatorId);
  // The section is optional: show nothing while loading, on error or with no comparisons.
  if (!data || data.length === 0) return null;
  return (
    <section aria-labelledby="comparisons-heading" className="flex flex-col gap-2">
      <h2 id="comparisons-heading" className="text-lg font-semibold">
        Compare with other indicators
      </h2>
      <ul className="flex flex-col gap-1 text-sm">
        {data.map((c) => (
          <li key={c.id}>
            <Link href={`/comparisons/${c.id}`} className="underline underline-offset-2">
              {c.name}
            </Link>
            <span className="text-zinc-600 dark:text-zinc-400"> · {c.labels.join(", ")}</span>
          </li>
        ))}
      </ul>
    </section>
  );
}
