"use client";

import { useState } from "react";

import type { BriefDetail, SeriesOption, Transformation } from "@/lib/api/client";
import { useAddBriefSeries, useRemoveBriefSeries, useSeriesList } from "@/lib/api/queries";
import { formatDate } from "@/lib/format";

import { ErrorMessage, Loading } from "./QueryStatus";
import { SeriesPicker } from "./SeriesPicker";

const VALUES: { id: Transformation; label: string }[] = [
  { id: "level", label: "Published values" },
  { id: "pct_change_previous", label: "% change on previous period" },
  { id: "pct_change_year", label: "% change on a year earlier" },
];

const linkClass = "underline underline-offset-2 disabled:opacity-60";

type Props = {
  brief: BriefDetail;
  /** Whether a filled-in section has the user's own wording, which changes do not touch. */
  hasEdits: boolean;
  onChanged: (brief: BriefDetail) => void;
};

/** The series in a brief, with controls to add and remove them (Spec.md BRIEF-7). */
export function BriefSeriesList({ brief, hasEdits, onChanged }: Props) {
  const [adding, setAdding] = useState(false);
  const [message, setMessage] = useState("");
  const add = useAddBriefSeries(brief.id);
  const remove = useRemoveBriefSeries(brief.id);
  const busy = add.isPending || remove.isPending;
  const error = add.error ?? remove.error;

  function done(what: string) {
    const kept = hasEdits
      ? " Sections you have edited keep your text. Use Restore original to take the new version."
      : "";
    return (changed: BriefDetail) => {
      setMessage(`${what}.${kept}`);
      onChanged(changed);
    };
  }

  return (
    <section
      aria-labelledby="brief-series-heading"
      className="flex flex-col gap-3 text-sm print:hidden"
    >
      <h2 id="brief-series-heading" className="text-lg font-semibold">
        Series in this brief ({brief.series.length})
      </h2>
      <ul className="flex flex-col divide-y divide-zinc-200 dark:divide-zinc-800">
        {brief.series.map((s) => (
          <li
            key={`${s.series_id}:${s.transform}`}
            className="flex items-start justify-between gap-4 py-2"
          >
            <div className="min-w-0">
              <p className="font-medium">{s.label}</p>
              <p className="text-zinc-600 dark:text-zinc-400">
                {s.subtitle}
                {s.retrieved_at && `. Retrieved ${formatDate(s.retrieved_at)}`}
              </p>
            </div>
            {brief.series.length > 1 && (
              <button
                type="button"
                disabled={busy}
                aria-label={`Remove ${s.label}`}
                onClick={() => {
                  add.reset();
                  remove.mutate(
                    { series_id: s.series_id, transform: s.transform },
                    { onSuccess: done(`Removed ${s.label}`) },
                  );
                }}
                className={linkClass}
              >
                Remove
              </button>
            )}
          </li>
        ))}
      </ul>
      <button
        type="button"
        aria-expanded={adding}
        onClick={() => setAdding(!adding)}
        className="self-start rounded border border-zinc-300 px-3 py-1.5 font-medium hover:border-zinc-500 dark:border-zinc-700"
      >
        {adding ? "Close" : "Add series"}
      </button>
      <p aria-live="polite" className={message || busy ? undefined : "sr-only"}>
        {busy ? "Updating the brief…" : message}
      </p>
      {error && <ErrorMessage error={error} />}
      {adding && (
        <AddSeries
          brief={brief}
          busy={busy}
          onAdd={(option, transform) => {
            remove.reset();
            add.mutate(
              { series_id: option.id, transform },
              { onSuccess: done(`Added ${option.label}`) },
            );
          }}
        />
      )}
    </section>
  );
}

function AddSeries({
  brief,
  busy,
  onAdd,
}: {
  brief: BriefDetail;
  busy: boolean;
  onAdd: (option: SeriesOption, transform: Transformation) => void;
}) {
  const [transform, setTransform] = useState<Transformation>("level");
  const { data: options, error, isPending } = useSeriesList();
  if (isPending) return <Loading label="series" />;
  if (error) return <ErrorMessage error={error} />;

  function reasonFor(s: SeriesOption): string | null {
    if (brief.series.some((x) => x.series_id === s.id && x.transform === transform)) {
      return "Already in this brief";
    }
    if (transform !== "level" && s.unit.startsWith("%")) {
      return "Already in per cent, so only its published values are shown";
    }
    return null;
  }

  return (
    <div className="flex flex-col gap-3 rounded border border-zinc-200 p-4 dark:border-zinc-800">
      <p className="text-zinc-600 dark:text-zinc-400">
        Any series can be added, over the dates this brief covers. It shares a chart with series of
        the same type and seasonal adjustment, or gets its own. Each is shown at its own frequency.
      </p>
      <label className="flex flex-col gap-1">
        <span className="text-zinc-600 dark:text-zinc-400">Show as</span>
        <select
          value={transform}
          onChange={(e) => setTransform(e.target.value as Transformation)}
          className="self-start rounded border border-zinc-300 px-2 py-1.5 dark:border-zinc-700 dark:bg-zinc-900"
        >
          {VALUES.map((v) => (
            <option key={v.id} value={v.id}>
              {v.label}
            </option>
          ))}
        </select>
      </label>
      <SeriesPicker
        heading="Choose a series"
        options={options}
        selected={[]}
        reasonFor={reasonFor}
        onAdd={(id) => {
          const option = options.find((s) => s.id === id);
          if (option && !busy) onAdd(option, transform);
        }}
      />
    </div>
  );
}
