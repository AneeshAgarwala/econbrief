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
      <h2 id="picker-heading" className="font-display text-xl font-semibold">
        {heading}
      </h2>
      <div className="grid grid-cols-2 gap-2 text-sm">
        {FILTERS.map(({ key, label, text }) => (
          <label key={key} className="flex min-w-0 flex-col gap-1">
            <span className="text-muted">{label}</span>
            <select
              value={filters[key]}
              onChange={(e) => setFilters({ ...filters, [key]: e.target.value })}
              className="rounded border border-control bg-paper px-2 py-1.5"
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
      <p className="text-sm text-muted" aria-live="polite">
        {shown.length} of {options.length} series
      </p>
      <ul className="flex max-h-[36rem] flex-col overflow-y-auto rounded border border-line bg-paper text-sm">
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
                "flex items-start justify-between gap-2 border-b border-line px-2 py-2.5 " +
                (reason === null ? "cursor-grab" : "bg-tint")
              }
            >
              <div className="min-w-0">
                <p className="font-medium">{s.label}</p>
                <p className="text-muted">{s.subtitle}</p>
                {reason && (
                  <p id={`reason-${s.id}`} className="text-muted italic">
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
                className="shrink-0 rounded border border-line bg-paper px-2 py-1 font-medium hover:border-brand hover:text-brand aria-disabled:cursor-not-allowed aria-disabled:border-dashed aria-disabled:text-muted"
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
