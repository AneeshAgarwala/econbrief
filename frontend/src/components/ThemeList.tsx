"use client";

import Link from "next/link";

import { useThemes } from "@/lib/api/queries";

import { ErrorMessage, Loading } from "./QueryStatus";

export function ThemeList() {
  const { data, error, isPending } = useThemes();
  if (isPending) return <Loading label="themes" />;
  if (error) return <ErrorMessage error={error} />;
  return (
    <ul className="grid gap-3 sm:grid-cols-2">
      {data.map((theme) => (
        <li key={theme.id}>
          <Link
            href={`/themes/${theme.id}`}
            className="block rounded border border-zinc-200 p-4 hover:border-zinc-400 dark:border-zinc-800 dark:hover:border-zinc-600"
          >
            <span className="block font-medium">{theme.name}</span>
            <span className="text-sm text-zinc-600 dark:text-zinc-400">
              {theme.indicator_count} {theme.indicator_count === 1 ? "indicator" : "indicators"}
            </span>
          </Link>
        </li>
      ))}
    </ul>
  );
}
