"use client";

import Link from "next/link";

import { useKeyIndicators } from "@/lib/api/queries";
import { formatAlso, formatValue } from "@/lib/format";

/** The latest value of one indicator from each theme. */
export function KeyFigures() {
  const { data } = useKeyIndicators();
  // The page works without this section, and the theme list reports any API failure.
  if (!data || data.length === 0) return null;
  return (
    <section aria-labelledby="key-heading" className="flex flex-col gap-3">
      <h2 id="key-heading" className="text-lg font-semibold">
        Latest figures
      </h2>
      <ul className="grid gap-3 sm:grid-cols-2">
        {data.map(({ id, name, latest, also_latest }) => (
          <li key={id} className="rounded border border-zinc-200 p-4 dark:border-zinc-800">
            <Link href={`/indicators/${id}`} className="font-medium hover:underline">
              {name}
            </Link>
            {latest ? (
              <>
                <p className="mt-1 text-2xl font-semibold tabular-nums">
                  {formatValue(latest.display_value, latest.unit)}
                </p>
                <p className="text-sm text-zinc-600 dark:text-zinc-400">
                  {latest.measure}, {latest.period_label}
                </p>
                {also_latest.map((v) => (
                  <p key={v.series_id} className="text-sm text-zinc-600 dark:text-zinc-400">
                    {formatAlso(v, latest.period_label)}
                  </p>
                ))}
              </>
            ) : (
              <p className="text-sm text-zinc-600 dark:text-zinc-400">No data yet</p>
            )}
          </li>
        ))}
      </ul>
    </section>
  );
}
