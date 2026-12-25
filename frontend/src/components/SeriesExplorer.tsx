"use client";

import { chartUrl, csvUrl, type SeriesInfo, type Transformation } from "@/lib/api/client";
import { useObservations } from "@/lib/api/queries";
import { frequencyLabel } from "@/lib/format";
import {
  dateToMonth,
  DEFAULT_PRESET,
  monthToDate,
  presetStart,
  PRESETS,
  type Preset,
} from "@/lib/ranges";
import { useUrlState } from "@/lib/url-state";

import { ChartDownloads } from "./ChartDownloads";
import { Citation } from "./Citation";
import { CreateBrief } from "./CreateBrief";
import { CustomRange } from "./CustomRange";
import { ObservationTable } from "./ObservationTable";
import { ErrorMessage, Loading } from "./QueryStatus";
import { SeriesChart } from "./SeriesChart";

type RangeChoice = Preset | "custom";

const RANGES: { id: RangeChoice; label: string }[] = [
  ...PRESETS,
  { id: "custom", label: "Custom" },
];

/** Series that differ only by seasonal adjustment share a view. */
function viewKey(s: SeriesInfo): string {
  return `${s.name}|${s.measure}|${s.frequency}`;
}

function viewLabel(s: SeriesInfo): string {
  return `${s.name}: ${s.measure}, ${frequencyLabel(s.frequency)}`;
}

export function SeriesExplorer({ series }: { series: SeriesInfo[] }) {
  const [params, update] = useUrlState();
  const range = RANGES.find((r) => r.id === params.get("range"))?.id ?? DEFAULT_PRESET;
  const customStart = params.get("from") ?? "";
  const customEnd = params.get("to") ?? "";

  const selected = series.find((s) => s.id === params.get("series")) ?? series[0];
  const views = [...new Map(series.map((s) => [viewKey(s), s])).values()];
  const variants = selected ? series.filter((s) => viewKey(s) === viewKey(selected)) : [];

  const latest = selected?.latest?.period_start ?? null;
  const start =
    range === "custom"
      ? monthToDate(customStart)
      : presetStart(latest, selected?.frequency ?? "M", range);
  const end = range === "custom" ? monthToDate(customEnd) : null;

  // Keep the chosen transformation across series that offer it; otherwise show the level.
  const transformations = selected?.transformations ?? [];
  const transform: Transformation =
    transformations.find((t) => t.id === params.get("show"))?.id ?? "level";

  const { data, error, isPending, isFetching } = useObservations(
    selected?.id ?? "",
    start,
    end,
    transform,
  );

  if (!selected) return null;

  function select(id: string) {
    update({ series: id === series[0]?.id ? null : id });
  }

  function chooseView(key: string) {
    const options = series.filter((s) => viewKey(s) === key);
    // Keep the current adjustment when the new view publishes it.
    const same = options.find((s) => s.seasonal_adjustment === selected?.seasonal_adjustment);
    select((same ?? options[0] ?? selected!).id);
  }

  function chooseRange(choice: RangeChoice) {
    if (choice === "custom") {
      if (range !== "custom") {
        update({ range: choice, from: dateToMonth(start), to: dateToMonth(latest) });
      }
    } else {
      update({ range: choice === DEFAULT_PRESET ? null : choice, from: null, to: null });
    }
  }

  return (
    <section aria-labelledby="explore-heading" className="flex flex-col gap-4">
      <h2 id="explore-heading" className="text-lg font-semibold">
        Explore the data
      </h2>

      <div className="flex flex-wrap items-end gap-4 text-sm">
        {views.length > 1 && (
          <label className="flex max-w-full flex-col gap-1">
            <span className="text-zinc-600 dark:text-zinc-400">Series</span>
            <select
              value={viewKey(selected)}
              onChange={(e) => chooseView(e.target.value)}
              className="max-w-full rounded border border-zinc-300 px-2 py-1.5 dark:border-zinc-700 dark:bg-zinc-900"
            >
              {views.map((v) => (
                <option key={viewKey(v)} value={viewKey(v)}>
                  {viewLabel(v)}
                </option>
              ))}
            </select>
          </label>
        )}

        <fieldset className="flex flex-col gap-1">
          <legend className="mb-1 text-zinc-600 dark:text-zinc-400">Seasonal adjustment</legend>
          <div className="flex flex-wrap gap-1">
            {variants.map((v) => (
              <label
                key={v.id}
                className="cursor-pointer rounded border border-zinc-300 px-2 py-1.5 has-checked:border-zinc-900 has-checked:bg-zinc-900 has-checked:text-white has-focus-visible:outline-2 has-focus-visible:outline-offset-2 dark:border-zinc-700 dark:has-checked:bg-zinc-100 dark:has-checked:text-zinc-900"
              >
                <input
                  type="radio"
                  name="adjustment"
                  value={v.id}
                  checked={v.id === selected.id}
                  onChange={() => select(v.id)}
                  className="sr-only"
                />
                {v.seasonal_adjustment}
              </label>
            ))}
          </div>
        </fieldset>

        {transformations.length > 1 && (
          <fieldset className="flex flex-col gap-1">
            <legend className="mb-1 text-zinc-600 dark:text-zinc-400">Show as</legend>
            <div className="flex flex-wrap gap-1">
              {transformations.map((t) => (
                <label
                  key={t.id}
                  className="cursor-pointer rounded border border-zinc-300 px-2 py-1.5 has-checked:border-zinc-900 has-checked:bg-zinc-900 has-checked:text-white has-focus-visible:outline-2 has-focus-visible:outline-offset-2 dark:border-zinc-700 dark:has-checked:bg-zinc-100 dark:has-checked:text-zinc-900"
                >
                  <input
                    type="radio"
                    name="transformation"
                    value={t.id}
                    checked={t.id === transform}
                    onChange={() => update({ show: t.id === "level" ? null : t.id })}
                    className="sr-only"
                  />
                  {t.label}
                </label>
              ))}
            </div>
          </fieldset>
        )}

        <fieldset className="flex flex-col gap-1">
          <legend className="mb-1 text-zinc-600 dark:text-zinc-400">Range</legend>
          <div className="flex flex-wrap gap-1">
            {RANGES.map((p) => (
              <button
                key={p.id}
                type="button"
                aria-pressed={range === p.id}
                onClick={() => chooseRange(p.id)}
                className="rounded border border-zinc-300 px-2 py-1.5 aria-pressed:border-zinc-900 aria-pressed:bg-zinc-900 aria-pressed:text-white dark:border-zinc-700 dark:aria-pressed:bg-zinc-100 dark:aria-pressed:text-zinc-900"
              >
                {p.label}
              </button>
            ))}
          </div>
        </fieldset>

        {range === "custom" && (
          <CustomRange from={customStart} to={customEnd} onChange={(change) => update(change)} />
        )}
      </div>

      <p className="text-sm text-zinc-600 dark:text-zinc-400" aria-live="polite">
        Showing: {data?.subtitle ?? selected.subtitle}
        {isFetching && !isPending && " (updating…)"}
      </p>
      {transformations.length === 1 && selected.unit.startsWith("%") && (
        <p className="text-sm text-zinc-600 dark:text-zinc-400">
          This series is already in per cent, so it is shown as published. % changes are offered for
          indexes and levels only.
        </p>
      )}

      {isPending ? (
        <Loading label="chart" />
      ) : error ? (
        <ErrorMessage error={error} />
      ) : data.observations.length === 0 ? (
        <p className="text-sm text-zinc-600 dark:text-zinc-400">
          There are no observations in this range. Choose a wider range.
        </p>
      ) : (
        <>
          <SeriesChart spec={data.chart} />
          <ChartDownloads
            href={(format) =>
              chartUrl(`/series/${selected.id}/observations`, format, start, end, { transform })
            }
          />
          {data.note && <p className="text-sm text-zinc-600 dark:text-zinc-400">{data.note}</p>}
          <CreateBrief view={{ series_id: selected.id, start, end, transform }} />
          <div className="flex items-center justify-between gap-4">
            <h3 className="text-sm font-medium">
              Data ({data.observations.length}{" "}
              {data.observations.length === 1 ? "period" : "periods"})
            </h3>
            <a
              href={csvUrl(selected.id, start, end, transform)}
              className="rounded border border-zinc-300 px-3 py-1.5 text-sm font-medium hover:border-zinc-500 dark:border-zinc-700"
            >
              Download CSV
            </a>
          </div>
          <ObservationTable
            rows={data.observations}
            unit={data.unit}
            caption={`${selected.name}: ${data.subtitle}`}
          />
          <Citation key={selected.id} text={selected.citation} />
        </>
      )}
    </section>
  );
}
