import type { Guidance, SeriesInfo } from "@/lib/api/client";
import { frequencyLabel } from "@/lib/format";

import { AwaitingReview, References } from "./References";

const unique = (values: string[]) => [...new Set(values)].join(", ");

/** What the indicator is, how to read it, and its limitations (GUID-1 to GUID-4). */
export function IndicatorGuidance({
  guidance,
  series,
}: {
  guidance: Guidance;
  series: SeriesInfo[];
}) {
  const names = new Map(series.map((s) => [s.id, `${s.name} (${s.subtitle})`]));
  const facts: [string, string][] = [
    ["Definition", guidance.definition],
    ["Unit", unique(series.map((s) => s.unit))],
    ["Frequency", unique(series.map((s) => frequencyLabel(s.frequency)))],
    ["Seasonal adjustment", unique(series.map((s) => s.seasonal_adjustment))],
    ["Source", unique(series.map((s) => s.source.name))],
    ...(guidance.data_origin ? [["Data origin", guidance.data_origin] as [string, string]] : []),
    ["Release timing", guidance.release_timing],
  ];
  return (
    <section aria-labelledby="guidance-heading" className="panel flex flex-col gap-4">
      <h2 id="guidance-heading" className="font-display text-xl font-semibold">
        About this indicator
      </h2>
      {guidance.awaiting_review && <AwaitingReview />}
      <p className="max-w-3xl">{guidance.context}</p>
      <dl className="grid max-w-3xl gap-x-4 gap-y-1 text-sm sm:grid-cols-[max-content_1fr] sm:gap-y-2">
        {facts.map(([term, value]) => (
          <div key={term} className="contents">
            <dt className="text-muted">{term}</dt>
            <dd className="mb-2 sm:mb-0">{value}</dd>
          </div>
        ))}
      </dl>

      <h3 className="font-medium">Known breaks and changes</h3>
      {guidance.breaks.length === 0 ? (
        <p className="text-sm text-muted">EconBrief has not recorded any for these series.</p>
      ) : (
        <ul className="flex max-w-3xl flex-col gap-3 text-sm">
          {guidance.breaks.map((b) => (
            <li key={`${b.start}-${b.label}`}>
              <span className="font-medium">
                {b.period_label}: {b.label}.
              </span>{" "}
              {b.note}
              {b.series_ids.length < series.length && (
                <span className="block text-xs text-muted">
                  Affects: {b.series_ids.map((id) => names.get(id) ?? id).join("; ")}
                </span>
              )}
            </li>
          ))}
        </ul>
      )}
      <p className="text-sm text-muted">
        This list may not be complete. Check the official notes before comparing distant periods.
      </p>

      <h3 className="font-medium">Official notes</h3>
      <References references={guidance.references} />
    </section>
  );
}
