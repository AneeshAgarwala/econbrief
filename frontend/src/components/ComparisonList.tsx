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
    <ul className="panel divide-y divide-line py-2 md:py-2">
      {data.map((c) => (
        <li key={c.id} className="relative py-3.5">
          <Link
            href={`/comparisons/${c.id}`}
            className="font-medium after:absolute after:inset-0 hover:text-brand"
          >
            {c.name}
          </Link>
          <span className="block text-sm text-muted">{c.labels.join(", ")}</span>
        </li>
      ))}
    </ul>
  );
}
