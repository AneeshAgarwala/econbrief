"use client";

import { useState } from "react";

import { type ComparisonDetail, comparisonPath, csvUrl } from "@/lib/api/client";
import { useComparisonObservations } from "@/lib/api/queries";
import { dateToMonth, monthToDate, presetStart, PRESETS, type Preset } from "@/lib/ranges";

import { ObservationTable } from "./ObservationTable";
import { ErrorMessage, Loading } from "./QueryStatus";
import { SeriesChart } from "./SeriesChart";

type RangeChoice = "shared" | Preset | "custom";

const RANGES: { id: RangeChoice; label: string }[] = [
  { id: "shared", label: "Shared period" },
  ...PRESETS,
  { id: "custom", label: "Custom" },
];

const choiceClass =
  "rounded border border-zinc-300 px-2 py-1.5 dark:border-zinc-700 " +
  "aria-pressed:border-zinc-900 aria-pressed:bg-zinc-900 aria-pressed:text-white " +
  "dark:aria-pressed:bg-zinc-100 dark:aria-pressed:text-zinc-900";

type Props = {
  comparison: ComparisonDetail;
  /** API path of the data; the predefined comparison's own path if omitted. */
  observationsPath?: string;
  /** Link to an Excel export of the view and range shown, where there is one. */
  excelHref?: (view: string, start: string | null, end: string | null) => string;
};

/** A comparison: view switch, range, chart and each series' data (COMP-1 to 3, COMP-5). */
export function ComparisonExplorer({ comparison, observationsPath, excelHref }: Props) {
  const [viewId, setViewId] = useState(comparison.views[0]?.id ?? "");
  const [range, setRange] = useState<RangeChoice>("shared");
  const [customStart, setCustomStart] = useState("");
  const [customEnd, setCustomEnd] = useState("");

  const view = comparison.views.find((v) => v.id === viewId) ?? comparison.views[0];
  const latest = view?.latest ?? null;
  // Series differ in frequency, so presets count months back from the latest period.
  const start =
    range === "custom"
      ? monthToDate(customStart)
      : range === "shared"
        ? (view?.shared_start ?? null)
        : presetStart(latest, "M", range);
  const end = range === "custom" ? monthToDate(customEnd) : null;

  const { data, error, isPending, isFetching } = useComparisonObservations(
    observationsPath ?? comparisonPath(comparison.id),
    view?.id ?? "",
    start,
    end,
  );

  if (!view) return null;

  function chooseRange(choice: RangeChoice) {
    if (choice === "custom" && range !== "custom") {
      setCustomStart(dateToMonth(start));
      setCustomEnd(dateToMonth(latest));
    }
    setRange(choice);
  }

  const notes = [...new Set(view.members.map((m) => m.note).filter((n) => n !== null))];

  return (
    <section aria-labelledby="compare-heading" className="flex flex-col gap-4">
      <h2 id="compare-heading" className="sr-only">
        Comparison chart and data
      </h2>
      <div className="flex flex-wrap items-end gap-4 text-sm">
        {comparison.views.length > 1 && (
          <fieldset className="flex flex-col gap-1">
            <legend className="mb-1 text-zinc-500">View</legend>
            <div className="flex gap-1">
              {comparison.views.map((v) => (
                <button
                  key={v.id}
                  type="button"
                  aria-pressed={v.id === view.id}
                  onClick={() => setViewId(v.id)}
                  className={choiceClass}
                >
                  {v.label}
                </button>
              ))}
            </div>
          </fieldset>
        )}

        <fieldset className="flex flex-col gap-1">
          <legend className="mb-1 text-zinc-500">Range</legend>
          <div className="flex flex-wrap gap-1">
            {RANGES.map((r) => (
              <button
                key={r.id}
                type="button"
                aria-pressed={range === r.id}
                onClick={() => chooseRange(r.id)}
                className={choiceClass}
              >
                {r.label}
              </button>
            ))}
          </div>
        </fieldset>

        {range === "custom" && (
          <div className="flex gap-2">
            <label className="flex flex-col gap-1">
              <span className="text-zinc-500">From</span>
              <input
                type="month"
                value={customStart}
                onChange={(e) => setCustomStart(e.target.value)}
                className="rounded border border-zinc-300 px-2 py-1 dark:border-zinc-700 dark:bg-zinc-900"
              />
            </label>
            <label className="flex flex-col gap-1">
              <span className="text-zinc-500">To</span>
              <input
                type="month"
                value={customEnd}
                onChange={(e) => setCustomEnd(e.target.value)}
                className="rounded border border-zinc-300 px-2 py-1 dark:border-zinc-700 dark:bg-zinc-900"
              />
            </label>
          </div>
        )}
      </div>

      {view.warning && (
        <p
          role="note"
          className="rounded border border-amber-300 bg-amber-50 p-3 text-sm text-amber-900 dark:border-amber-700 dark:bg-amber-950 dark:text-amber-100"
        >
          <strong>Two axes.</strong> {view.warning}
        </p>
      )}

      <div
        className="flex flex-col gap-1 text-sm text-zinc-600 dark:text-zinc-400"
        aria-live="polite"
      >
        <p>
          Showing: {view.label}
          {isFetching && !isPending && " (updating…)"}
        </p>
        {view.frequency_note && <p>{view.frequency_note}</p>}
        {notes.map((n) => (
          <p key={n}>{n}</p>
        ))}
      </div>

      {isPending ? (
        <Loading label="chart" />
      ) : error ? (
        <ErrorMessage error={error} />
      ) : data.members.every((m) => m.observations.length === 0) ? (
        <p className="text-sm text-zinc-600 dark:text-zinc-400">
          There are no observations in this range. Choose a wider range.
        </p>
      ) : (
        <>
          <SeriesChart spec={data.chart} />
          {excelHref && (
            <a
              href={excelHref(view.id, start, end)}
              className="self-start rounded border border-zinc-300 px-3 py-1.5 text-sm font-medium hover:border-zinc-500 dark:border-zinc-700"
            >
              Download Excel
            </a>
          )}
          {data.members.map((rows, i) => {
            const member = data.view.members[i];
            if (!member) return null;
            const count = rows.observations.length;
            return (
              <div key={rows.series_id} className="flex flex-col gap-2">
                <div className="flex items-center justify-between gap-4">
                  <h3 className="text-sm font-medium">
                    {member.label}{" "}
                    <span className="font-normal text-zinc-500">
                      ({member.subtitle}; {count} {count === 1 ? "period" : "periods"})
                    </span>
                  </h3>
                  <a
                    href={csvUrl(rows.series_id, start, end, member.transformation.id)}
                    className="shrink-0 rounded border border-zinc-300 px-3 py-1.5 text-sm font-medium hover:border-zinc-500 dark:border-zinc-700"
                    aria-label={`Download CSV: ${member.label}`}
                  >
                    Download CSV
                  </a>
                </div>
                <ObservationTable
                  rows={rows.observations}
                  unit={member.unit}
                  caption={`${member.label}: ${member.subtitle}`}
                />
              </div>
            );
          })}
        </>
      )}
    </section>
  );
}
