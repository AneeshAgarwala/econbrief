"use client";

import { useState } from "react";

import type { SeriesOption } from "@/lib/api/client";
import { blockedReason } from "@/lib/selection";

/** Drag data type, so that the drop area ignores anything that is not a series. */
export const SERIES_MIME = "application/x-econbrief-series";

const FREQUENCY_LABELS: Record<string, string> = { M: "Monthly", Q: "Quarterly" };

type FilterKey = "type" | "frequency" | "seasonal_adjustment" | "theme_id";

const FILTERS: { key: FilterKey; label: string; text: (s: SeriesOption) => string }[] = [
  { key: "type", label: "Type", text: (s) => s.type_label },
  { key: "frequency", label: "Frequency", text: (s) => FREQUENCY_LABELS[s.frequency] ?? "Other" },
  { key: "seasonal_adjustment", label: "Adjustment", text: (s) => s.seasonal_adjustment },
  { key: "theme_id", label: "Theme", text: (s) => s.theme_name },
];

const NO_FILTERS: Record<FilterKey, string> = {
  type: "",
  frequency: "",
  seasonal_adjustment: "",
  theme_id: "",
};

type Props = {
  options: SeriesOption[];
  selected: SeriesOption[];
  onAdd: (id: string) => void;
  /** Why a series cannot be added, or null if it can. By default, the rules of a comparison. */
  reasonFor?: (option: SeriesOption) => string | null;
  heading?: string;
};

/** The filters and the list of series to add, by button or by dragging (Spec.md COMP-5). */
export function SeriesPicker({
  options,
  selected,
  onAdd,
  reasonFor = (s) => blockedReason(s, selected),
  heading = "Series",
}: Props) {
  const [filters, setFilters] = useState(NO_FILTERS);
  const shown = options.filter((s) =>
    FILTERS.every(({ key }) => filters[key] === "" || s[key] === filters[key]),
  );

  return (
    <section aria-labelledby="picker-heading" className="flex flex-col gap-3">
      <h2 id="picker-heading" className="text-lg font-semibold">
        {heading}
      </h2>
      <div className="grid grid-cols-2 gap-2 text-sm">
        {FILTERS.map(({ key, label, text }) => (
          <label key={key} className="flex min-w-0 flex-col gap-1">
            <span className="text-zinc-600 dark:text-zinc-400">{label}</span>
            <select
              value={filters[key]}
              onChange={(e) => setFilters({ ...filters, [key]: e.target.value })}
              className="rounded border border-zinc-300 px-2 py-1.5 dark:border-zinc-700 dark:bg-zinc-900"
            >
              <option value="">All</option>
              {[...new Map(options.map((s) => [s[key], text(s)]))].map(([value, name]) => (
                <option key={value} value={value}>
                  {name}
                </option>
              ))}
            </select>
          </label>
        ))}
      </div>
      <p className="text-sm text-zinc-600 dark:text-zinc-400" aria-live="polite">
        {shown.length} of {options.length} series
      </p>
      <ul className="flex max-h-[36rem] flex-col gap-2 overflow-y-auto text-sm">
        {shown.map((s) => {
          const reason = reasonFor(s);
          return (
            <li
              key={s.id}
              draggable={reason === null}
              onDragStart={(e) => {
                e.dataTransfer.setData(SERIES_MIME, s.id);
                e.dataTransfer.effectAllowed = "copy";
              }}
              className={
                "flex items-start justify-between gap-2 rounded border border-zinc-200 p-2 dark:border-zinc-800 " +
                (reason === null ? "cursor-grab" : "bg-zinc-50 dark:bg-zinc-900")
              }
            >
              <div className="min-w-0">
                <p className="font-medium">{s.label}</p>
                <p className="text-zinc-600 dark:text-zinc-400">{s.subtitle}</p>
                {reason && (
                  <p id={`reason-${s.id}`} className="text-zinc-600 italic dark:text-zinc-400">
                    {reason}
                  </p>
                )}
              </div>
              {/* aria-disabled rather than disabled, so that focus is not lost after adding. */}
              <button
                type="button"
                aria-disabled={reason !== null}
                aria-describedby={reason ? `reason-${s.id}` : undefined}
                aria-label={`Add ${s.label} (${s.subtitle})`}
                onClick={() => {
                  if (reason === null) onAdd(s.id);
                }}
                className="shrink-0 rounded border border-zinc-300 px-2 py-1 font-medium hover:border-zinc-500 aria-disabled:cursor-not-allowed aria-disabled:border-dashed aria-disabled:text-zinc-600 dark:aria-disabled:text-zinc-400 dark:border-zinc-700"
              >
                Add
              </button>
            </li>
          );
        })}
      </ul>
    </section>
  );
}
