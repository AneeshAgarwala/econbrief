"use client";

import { useRef, useState } from "react";

import type { SeriesOption } from "@/lib/api/client";
import { MAX_SERIES } from "@/lib/selection";

import { SERIES_MIME } from "./SeriesPicker";

type Props = {
  ids: string[];
  options: SeriesOption[];
  onDropSeries: (id: string) => void;
  onRemove: (id: string) => void;
  onClear: () => void;
};

/** The chosen series, and the area to drop more on (Spec.md COMP-5). */
export function SelectedSeries({ ids, options, onDropSeries, onRemove, onClear }: Props) {
  const [over, setOver] = useState(false);
  const heading = useRef<HTMLHeadingElement>(null);

  return (
    <section
      aria-labelledby="selected-heading"
      onDragOver={(e) => {
        if (!e.dataTransfer.types.includes(SERIES_MIME)) return;
        e.preventDefault();
        setOver(true);
      }}
      onDragLeave={() => setOver(false)}
      onDrop={(e) => {
        setOver(false);
        const id = e.dataTransfer.getData(SERIES_MIME);
        if (!id) return;
        e.preventDefault();
        onDropSeries(id);
      }}
      className={
        "flex flex-col gap-2 rounded border-2 border-dashed p-4 text-sm " +
        (over
          ? "border-zinc-900 bg-zinc-50 dark:border-zinc-100 dark:bg-zinc-900"
          : "border-zinc-300 dark:border-zinc-700")
      }
    >
      <div className="flex items-center justify-between gap-4">
        <h2 ref={heading} id="selected-heading" tabIndex={-1} className="text-lg font-semibold">
          Selected ({ids.length} of {MAX_SERIES})
        </h2>
        {ids.length > 0 && (
          <button
            type="button"
            onClick={() => {
              onClear();
              heading.current?.focus();
            }}
            className="underline underline-offset-2"
          >
            Clear all
          </button>
        )}
      </div>
      {ids.length < 2 && (
        <p className="text-zinc-600 dark:text-zinc-400">
          {ids.length === 0
            ? "Drag a series here, or press Add. The first one sets the type and seasonal adjustment."
            : "Add at least one more series to compare."}
        </p>
      )}
      <ul className="flex flex-wrap gap-2">
        {ids.map((id) => {
          const label = options.find((s) => s.id === id)?.label ?? id;
          return (
            <li
              key={id}
              className="flex items-center gap-2 rounded border border-zinc-300 px-2 py-1 dark:border-zinc-700"
            >
              {label}
              <button
                type="button"
                aria-label={`Remove ${label}`}
                onClick={() => {
                  onRemove(id);
                  // The button is about to disappear, so move focus somewhere stable.
                  heading.current?.focus();
                }}
                className="px-1 font-medium"
              >
                ×
              </button>
            </li>
          );
        })}
      </ul>
    </section>
  );
}
