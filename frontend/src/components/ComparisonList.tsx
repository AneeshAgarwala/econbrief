"use client";

import Link from "next/link";

import { useComparisons } from "@/lib/api/queries";

import { ErrorMessage, Loading } from "./QueryStatus";

/** Every predefined comparison (Spec.md COMP-1). */
export function ComparisonList() {
  const { data, error, isPending } = useComparisons();
  if (isPending) return <Loading label="comparisons" />;
  if (error) return <ErrorMessage error={error} />;
  return (
    <ul className="flex flex-col gap-2 text-sm">
      {data.map((c) => (
        <li key={c.id}>
          <Link href={`/comparisons/${c.id}`} className="font-medium underline underline-offset-2">
            {c.name}
          </Link>
          <span className="block text-zinc-600 dark:text-zinc-400">{c.labels.join(", ")}</span>
        </li>
      ))}
    </ul>
  );
}
