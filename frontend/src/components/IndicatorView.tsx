"use client";

import Link from "next/link";

import type { SeriesInfo } from "@/lib/api/client";
import { useIndicator } from "@/lib/api/queries";
import { formatDate, formatValue, frequencyLabel } from "@/lib/format";

import { ErrorMessage, Loading } from "./QueryStatus";

function describeSeries(s: SeriesInfo): string {
  return `${s.measure}, ${s.unit}, ${s.seasonal_adjustment.toLowerCase()}, ${frequencyLabel(s.frequency)}`;
}

function sourceLine(s: SeriesInfo): string {
  const retrieved = s.last_retrieved_at ? `, retrieved ${formatDate(s.last_retrieved_at)}` : "";
  return `Source: ${s.source.id}, ${s.name} (series ${s.source_key})${retrieved}.`;
}

export function IndicatorView({ indicatorId }: { indicatorId: string }) {
  const { data, error, isPending } = useIndicator(indicatorId);
  if (isPending) return <Loading label="indicator" />;
  if (error) return <ErrorMessage error={error} />;

  const main = data.series[0];
  return (
    <>
      <nav aria-label="Breadcrumb" className="text-sm text-zinc-500">
        <Link href="/" className="hover:underline">
          Themes
        </Link>
        {" / "}
        <Link href={`/themes/${data.theme_id}`} className="hover:underline">
          {data.theme_name}
        </Link>
      </nav>
      <h1 className="text-2xl font-semibold tracking-tight">{data.name}</h1>
      <p className="text-zinc-700 dark:text-zinc-300">{data.description}</p>

      {main && (
        <section
          aria-labelledby="latest-heading"
          className="rounded border border-zinc-200 p-4 dark:border-zinc-800"
        >
          <h2 id="latest-heading" className="text-sm font-medium text-zinc-500">
            Latest value
          </h2>
          {main.latest ? (
            <>
              <p className="mt-1 text-3xl font-semibold tabular-nums">
                {formatValue(main.latest.display_value, main.latest.unit)}
              </p>
              <p className="text-sm text-zinc-600 dark:text-zinc-400">
                {main.latest.period_label} · {describeSeries(main)}
              </p>
            </>
          ) : (
            <p className="mt-1 text-sm text-zinc-600 dark:text-zinc-400">
              No observations have been retrieved for this series yet.
            </p>
          )}
          <dl className="mt-3 grid grid-cols-[max-content_1fr] gap-x-4 gap-y-1 text-sm">
            <dt className="text-zinc-500">Source</dt>
            <dd>{main.source.name}</dd>
            <dt className="text-zinc-500">Last updated</dt>
            <dd>
              {main.last_retrieved_at
                ? `Retrieved ${formatDate(main.last_retrieved_at)}`
                : "Not yet retrieved"}
              {main.source_published && `, published ${formatDate(main.source_published)}`}
            </dd>
          </dl>
          <p className="mt-3 text-xs text-zinc-500">{sourceLine(main)}</p>
        </section>
      )}

      <section aria-labelledby="series-heading" className="flex flex-col gap-2">
        <h2 id="series-heading" className="text-lg font-semibold">
          Available series
        </h2>
        <table className="w-full border-collapse text-left text-sm">
          <thead>
            <tr className="border-b border-zinc-300 text-zinc-500 dark:border-zinc-700">
              <th scope="col" className="py-2 pr-4 font-medium">
                Series
              </th>
              <th scope="col" className="py-2 pr-4 text-right font-medium">
                Latest value
              </th>
              <th scope="col" className="py-2 pr-4 font-medium">
                Period
              </th>
              <th scope="col" className="py-2 font-medium">
                Source data
              </th>
            </tr>
          </thead>
          <tbody>
            {data.series.map((s) => (
              <tr key={s.id} className="border-b border-zinc-200 align-top dark:border-zinc-800">
                <td className="py-2 pr-4">
                  <span className="block">{s.name}</span>
                  <span className="block text-xs text-zinc-500">{describeSeries(s)}</span>
                </td>
                <td className="py-2 pr-4 text-right tabular-nums">
                  {s.latest ? formatValue(s.latest.display_value, s.latest.unit) : "No data yet"}
                </td>
                <td className="py-2 pr-4 text-zinc-600 dark:text-zinc-400">
                  {s.latest?.period_label ?? "—"}
                </td>
                <td className="py-2">
                  <a
                    href={s.source_url}
                    className="underline underline-offset-2"
                    rel="noopener noreferrer"
                  >
                    {s.source.id} {s.source_dataset}
                  </a>
                  <span className="block text-xs text-zinc-500">{s.source.licence}</span>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </section>
    </>
  );
}
