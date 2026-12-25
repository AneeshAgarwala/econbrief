import Link from "next/link";

import type { IndicatorSummary } from "@/lib/api/client";
import { formatAlso, formatValue } from "@/lib/format";

export function IndicatorTable({
  indicators,
  showTheme = false,
}: {
  indicators: IndicatorSummary[];
  showTheme?: boolean;
}) {
  return (
    <table className="w-full border-collapse text-left text-sm">
      <thead>
        <tr className="border-b border-zinc-300 text-zinc-600 dark:text-zinc-400 dark:border-zinc-700">
          <th scope="col" className="py-2 pr-4 font-medium">
            Indicator
          </th>
          {showTheme && (
            <th scope="col" className="py-2 pr-4 font-medium">
              Theme
            </th>
          )}
          <th scope="col" className="py-2 pr-4 text-right font-medium">
            Latest value
          </th>
          <th scope="col" className="py-2 font-medium">
            Period
          </th>
        </tr>
      </thead>
      <tbody>
        {indicators.map((ind) => (
          <tr key={ind.id} className="border-b border-zinc-200 dark:border-zinc-800">
            <td className="py-2 pr-4">
              <Link
                href={`/indicators/${ind.id}`}
                className="font-medium underline-offset-2 hover:underline"
              >
                {ind.name}
              </Link>
              {ind.latest && (
                <span className="block text-xs text-zinc-600 dark:text-zinc-400">
                  {ind.latest.measure}, {ind.latest.seasonal_adjustment.toLowerCase()}
                </span>
              )}
            </td>
            {showTheme && (
              <td className="py-2 pr-4 text-zinc-600 dark:text-zinc-400">{ind.theme_name}</td>
            )}
            <td className="py-2 pr-4 text-right tabular-nums">
              {ind.latest ? formatValue(ind.latest.display_value, ind.latest.unit) : "No data yet"}
              {ind.also_latest.map((v) => (
                <span key={v.series_id} className="block text-xs text-zinc-600 dark:text-zinc-400">
                  {formatAlso(v, ind.latest?.period_label)}
                </span>
              ))}
            </td>
            <td className="py-2 text-zinc-600 dark:text-zinc-400">
              {ind.latest?.period_label ?? "—"}
            </td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}
