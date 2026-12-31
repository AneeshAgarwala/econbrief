"use client";

import Link from "next/link";

import type { ObservationRow } from "@/lib/api/client";
import { useKeyIndicators, useObservations } from "@/lib/api/queries";
import { formatValue } from "@/lib/format";

const INDICATOR = "cash-rate-target";

/**
 * The opening picture of the home page: the published cash rate target as a landscape. It is
 * data and not decoration, so it has a zero baseline, dates, a source line and a link.
 */
export function RateLandscape() {
  const { data, isPending } = useKeyIndicators();
  const latest = data?.find((i) => i.id === INDICATOR)?.latest;
  if (latest) return <Landscape seriesId={latest.series_id} />;
  return isPending ? <Space /> : null;
}

/** Holds the place of the picture, so that the page does not move when it loads. */
function Space() {
  return <div className="h-72" />;
}

const year = (row: ObservationRow) => Number(row.period_start.slice(0, 4));

function Landscape({ seriesId }: { seriesId: string }) {
  const { data, isPending } = useObservations(seriesId, null, null);
  if (isPending) return <Space />;

  const rows = data?.observations ?? [];
  const known = rows.filter((r) => r.value !== null);
  const first = known[0];
  const last = known.at(-1);
  // The page works without the picture, and the theme list reports any API failure.
  if (!data || !first || !last || first === last) return null;

  const top = Math.max(...known.map((r) => Number(r.value))) * 1.08;
  const x = (i: number) => (i / (rows.length - 1)) * 1000;
  const y = (r: ObservationRow) => 100 - (Number(r.value) / top) * 100;

  // A missing period breaks the shape and is never bridged.
  const runs: string[][] = [[]];
  rows.forEach((r, i) => {
    if (r.value === null) runs.push([]);
    else runs.at(-1)!.push(`${x(i).toFixed(2)} ${y(r).toFixed(2)}`);
  });
  const shapes = runs.filter((run) => run.length > 1);

  const decades = rows.flatMap((r, i) =>
    year(r) % 10 === 0 && r.period_start.slice(5, 7) === "01" ? [{ year: year(r), at: x(i) }] : [],
  );
  const { series } = data;

  return (
    <figure className="flex flex-col">
      <div className="relative h-56">
        <svg
          viewBox="0 0 1000 100"
          preserveAspectRatio="none"
          className="absolute inset-0 size-full"
          role="img"
          aria-label={`${series.name}, ${series.subtitle}, from ${first.period_label} to ${last.period_label}`}
        >
          <defs>
            <linearGradient id="landscape" x1="0" y1="0" x2="0" y2="1">
              <stop stopColor="#c3cf57" stopOpacity="0.75" />
              <stop offset="1" stopColor="#8d9c34" stopOpacity="0.15" />
            </linearGradient>
          </defs>
          {shapes.map((run) => (
            <g key={run[0]}>
              <path
                d={`M${run[0]!.split(" ")[0]} 100L${run.join("L")}L${run.at(-1)!.split(" ")[0]} 100Z`}
                fill="url(#landscape)"
              />
              <path
                d={`M${run.join("L")}`}
                className="fill-none stroke-brand"
                strokeWidth="2.5"
                strokeLinejoin="round"
                vectorEffect="non-scaling-stroke"
              />
            </g>
          ))}
        </svg>
        <Mark row={first} unit={data.unit} className="top-0 left-[3.5%]" />
        <Mark
          row={last}
          unit={data.unit}
          className="right-6 pb-3 text-right"
          style={{ bottom: `${100 - y(last)}%` }}
        />
      </div>
      <div className="relative h-7 border-t border-control text-xs text-muted" aria-hidden="true">
        {decades.map((d) => (
          <span
            key={d.year}
            className="absolute top-1.5 -translate-x-1/2 tabular-nums"
            style={{ left: `${d.at / 10}%` }}
          >
            {d.year}
          </span>
        ))}
      </div>
      <figcaption className="mx-auto flex w-full max-w-6xl flex-wrap justify-between gap-x-6 gap-y-1 px-6 pt-2 pb-5 text-xs text-muted">
        <span>
          <Link
            href={`/indicators/${INDICATOR}`}
            className="font-medium text-ink underline underline-offset-2"
          >
            {series.name}
          </Link>
          , {series.subtitle}
        </span>
        <span>{series.source_line}</span>
      </figcaption>
    </figure>
  );
}

function Mark({
  row,
  unit,
  className,
  style,
}: {
  row: ObservationRow;
  unit: string;
  className: string;
  style?: React.CSSProperties;
}) {
  return (
    <p className={`absolute text-xs text-muted ${className}`} style={style}>
      <span className="block font-display text-xl font-semibold text-ink">
        {formatValue(row.display_value, unit)}
      </span>
      {row.period_label}
    </p>
  );
}
