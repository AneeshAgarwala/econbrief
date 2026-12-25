"use client";

import { usePathname, useSearchParams } from "next/navigation";

import { comparePath, excelUrl } from "@/lib/api/client";
import { useCustomComparison, useSeriesList } from "@/lib/api/queries";
import { blockedReason, MIN_SERIES } from "@/lib/selection";

import { ComparisonExplorer } from "./ComparisonExplorer";
import { ErrorMessage, Loading } from "./QueryStatus";
import { SelectedSeries } from "./SelectedSeries";
import { SeriesPicker } from "./SeriesPicker";

/** Compare chosen series. The selection is kept in the URL, so it can be bookmarked (COMP-5). */
export function CompareView() {
  const pathname = usePathname();
  const params = useSearchParams();
  const ids = [...new Set(params.getAll("series"))];
  const { data: options, error, isPending } = useSeriesList();

  if (isPending) return <Loading label="series" />;
  if (error) return <ErrorMessage error={error} />;

  const selected = ids.flatMap((id) => options.find((s) => s.id === id) ?? []);

  function select(next: string[]) {
    // Keep the chosen view and range, until nothing is selected.
    const rest = next.length === 0 ? [] : [...params].filter(([key]) => key !== "series");
    const query = new URLSearchParams([
      ...next.map((id) => ["series", id] as [string, string]),
      ...rest,
    ]).toString();
    window.history.replaceState(null, "", query ? `${pathname}?${query}` : pathname);
  }

  function add(id: string) {
    const option = options?.find((s) => s.id === id);
    if (option && blockedReason(option, selected) === null) select([...ids, id]);
  }

  return (
    <div className="grid gap-8 lg:grid-cols-[22rem_minmax(0,1fr)]">
      <SeriesPicker options={options} selected={selected} onAdd={add} />
      <div className="flex min-w-0 flex-col gap-6">
        <SelectedSeries
          ids={ids}
          options={options}
          onDropSeries={add}
          onRemove={(id) => select(ids.filter((x) => x !== id))}
          onClear={() => select([])}
        />
        {ids.length >= MIN_SERIES && <CustomComparison ids={ids} />}
      </div>
    </div>
  );
}

function CustomComparison({ ids }: { ids: string[] }) {
  const { data, error, isPending } = useCustomComparison(ids);
  if (isPending) return <Loading label="comparison" />;
  if (error) return <ErrorMessage error={error} />;

  // While a changed selection loads, `data` is still the previous comparison, so take the
  // series from it and not from the URL.
  const shown = data.views[0]?.members.map((m) => m.series.id) ?? [];
  return (
    <>
      <p className="text-sm text-zinc-600 dark:text-zinc-400">{data.context_note}</p>
      <ComparisonExplorer
        comparison={data}
        observationsPath={comparePath(shown, "/observations")}
        excelHref={(view, start, end) => excelUrl(shown, view, start, end)}
      />
    </>
  );
}
