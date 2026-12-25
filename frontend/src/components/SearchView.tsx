"use client";

import { useSearch } from "@/lib/api/queries";

import { IndicatorTable } from "./IndicatorTable";
import { ErrorMessage, Loading } from "./QueryStatus";

export function SearchView({ query }: { query: string }) {
  const { data, error, isPending, fetchStatus } = useSearch(query);
  if (!query.trim())
    return <p className="text-sm text-zinc-600 dark:text-zinc-400">Enter a word to search for.</p>;
  if (isPending && fetchStatus !== "idle") return <Loading label="results" />;
  if (error) return <ErrorMessage error={error} />;
  if (!data) return null;
  if (data.results.length === 0) {
    return (
      <p className="text-sm text-zinc-600 dark:text-zinc-400">
        No indicators match “{data.query}”. Try a broader word, such as “prices” or “rates”.
      </p>
    );
  }
  return (
    <>
      <p className="text-sm text-zinc-600 dark:text-zinc-400">
        {data.results.length} {data.results.length === 1 ? "indicator matches" : "indicators match"}{" "}
        “{data.query}”
      </p>
      <IndicatorTable indicators={data.results} showTheme />
    </>
  );
}
