"use client";

import Link from "next/link";

import { useIndicator } from "@/lib/api/queries";
import { formatAlso, formatDate, formatValue } from "@/lib/format";
import { usePageTitle } from "@/lib/use-page-title";

import { IndicatorGuidance } from "./IndicatorGuidance";
import { IndicatorComparisons } from "./IndicatorComparisons";
import { ErrorMessage, Loading } from "./QueryStatus";
import { SeriesExplorer } from "./SeriesExplorer";

export function IndicatorView({ indicatorId }: { indicatorId: string }) {
  const { data, error, isPending } = useIndicator(indicatorId);
  usePageTitle(data?.name);
  if (isPending) return <Loading label="indicator" />;
  if (error) return <ErrorMessage error={error} />;

  const main = data.series[0];
  return (
    <>
      <nav aria-label="Breadcrumb" className="text-sm text-muted">
        <Link href="/" className="hover:underline">
          Themes
        </Link>
        {" / "}
        <Link href={`/themes/${data.theme_id}`} className="hover:underline">
          {data.theme_name}
        </Link>
      </nav>
      <h1 className="font-display text-3xl font-semibold tracking-tight">{data.name}</h1>
      <p className="max-w-3xl">{data.description}</p>

      {main && (
        <section
          aria-labelledby="latest-heading"
          className="on-olive olive-gradient grid gap-x-12 gap-y-6 rounded-xl p-6 md:grid-cols-2 md:p-8"
        >
          <div>
            <h2 id="latest-heading" className="text-sm font-medium text-muted">
              Latest value
            </h2>
            {main.latest ? (
              <>
                <p className="mt-2 mb-3 font-display text-5xl font-semibold tracking-tight tabular-nums">
                  {formatValue(main.latest.display_value, main.latest.unit)}
                </p>
                <p className="text-sm text-muted">
                  {main.latest.period_label} · {main.subtitle}
                </p>
                {data.also_latest.map((v) => (
                  <p key={v.series_id} className="mt-2">
                    <span className="font-semibold tabular-nums">
                      {formatAlso(v, main.latest?.period_label)}
                    </span>
                    {v.calculated && (
                      <span className="text-sm text-muted"> (calculated by EconBrief)</span>
                    )}
                  </p>
                ))}
              </>
            ) : (
              <p className="mt-1 text-sm text-muted">
                No observations have been retrieved for this series yet.
              </p>
            )}
          </div>
          <div>
            <dl className="grid grid-cols-[max-content_1fr] gap-x-4 gap-y-1 text-sm">
              <dt className="text-muted">Source</dt>
              <dd>{main.source.name}</dd>
              <dt className="text-muted">Last updated</dt>
              <dd>
                {main.last_retrieved_at
                  ? `Retrieved ${formatDate(main.last_retrieved_at)}`
                  : "Not yet retrieved"}
                {main.source_published && `, published ${formatDate(main.source_published)}`}
              </dd>
              {main.last_checked_at && (
                <>
                  <dt className="text-muted">Last checked</dt>
                  <dd>{formatDate(main.last_checked_at)}</dd>
                </>
              )}
            </dl>
            {main.update_due && (
              <p role="note" className="mt-3 text-sm text-notice">
                A newer release has probably been published but is not in EconBrief yet. Check the
                source before relying on this value.
              </p>
            )}
            <p className="mt-3 text-xs text-muted">{main.source_line}</p>
          </div>
        </section>
      )}

      <SeriesExplorer series={data.series} />

      <IndicatorGuidance guidance={data.guidance} series={data.series} />

      <IndicatorComparisons indicatorId={data.id} />

      <section aria-labelledby="series-heading" className="flex flex-col gap-2">
        <h2 id="series-heading" className="font-display text-xl font-semibold">
          Available series
        </h2>
        <div
          className="panel overflow-x-auto"
          role="region"
          aria-label="Available series: table"
          tabIndex={0}
        >
          <table className="w-full border-collapse text-left text-sm">
            <thead>
              <tr className="border-b border-line text-muted">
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
                <tr key={s.id} className="border-b border-line align-top">
                  <td className="py-2 pr-4">
                    <span className="block">{s.name}</span>
                    <span className="block text-xs text-muted">{s.subtitle}</span>
                  </td>
                  <td className="py-2 pr-4 text-right tabular-nums">
                    {s.latest ? formatValue(s.latest.display_value, s.latest.unit) : "No data yet"}
                  </td>
                  <td className="py-2 pr-4 text-muted">{s.latest?.period_label ?? "—"}</td>
                  <td className="py-2">
                    <a
                      href={s.source_url}
                      className="underline underline-offset-2"
                      rel="noopener noreferrer"
                    >
                      {s.source.id} {s.source_dataset}
                    </a>
                    <span className="block text-xs text-muted">{s.source.licence}</span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>
    </>
  );
}
