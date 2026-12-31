"use client";

import Link from "next/link";

import { useKeyIndicators } from "@/lib/api/queries";
import { formatAlso, formatValue } from "@/lib/format";

import { ThemeIcon } from "./ThemeIcon";

/** The latest value of one indicator from each theme. */
export function KeyFigures() {
  const { data } = useKeyIndicators();
  // The page works without this section, and the theme list reports any API failure.
  if (!data || data.length === 0) return null;
  return (
    <section aria-labelledby="key-heading" className="flex flex-col gap-4">
      <h2 id="key-heading" className="font-display text-xl font-semibold">
        Latest figures
      </h2>
      <ul className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {data.map(({ id, name, theme_id, latest, also_latest }) => (
          <li key={id} className="panel relative flex flex-col hover:border-brand">
            <ThemeIcon themeId={theme_id} className="mb-3 size-7 text-brand" />
            <Link
              href={`/indicators/${id}`}
              className="text-sm font-medium after:absolute after:inset-0 hover:text-brand lg:block lg:min-h-10"
            >
              {name}
            </Link>
            {latest ? (
              <>
                <p className="my-1 font-display text-3xl font-semibold tracking-tight tabular-nums">
                  {formatValue(latest.display_value, latest.unit)}
                </p>
                <p className="text-sm text-muted">
                  {latest.measure}, {latest.period_label}
                </p>
                {also_latest.map((v) => (
                  <p key={v.series_id} className="text-sm text-muted">
                    {formatAlso(v, latest.period_label)}
                  </p>
                ))}
              </>
            ) : (
              <p className="text-sm text-muted">No data yet</p>
            )}
          </li>
        ))}
      </ul>
    </section>
  );
}
