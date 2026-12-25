"use client";

import Link from "next/link";

import { useBriefs, useDeleteBrief } from "@/lib/api/queries";
import { formatDate } from "@/lib/format";

import { ErrorMessage, Loading } from "./QueryStatus";

/** Saved briefs, to reopen or delete (Spec.md BRIEF-6). */
export function BriefList() {
  const { data, error, isPending } = useBriefs();
  const remove = useDeleteBrief();
  if (isPending) return <Loading label="briefs" />;
  if (error) return <ErrorMessage error={error} />;
  if (data.length === 0) {
    return (
      <p className="text-sm text-zinc-600 dark:text-zinc-400">
        No briefs yet. Open an indicator, choose what to show, and select “Create brief”.
      </p>
    );
  }
  return (
    <>
      {remove.error && <ErrorMessage error={remove.error} />}
      <ul className="flex flex-col gap-3 text-sm">
        {data.map((b) => (
          <li
            key={b.id}
            className="flex items-start justify-between gap-4 rounded border border-zinc-200 p-4 dark:border-zinc-800"
          >
            <div className="min-w-0">
              <Link href={`/briefs/${b.id}`} className="font-medium hover:underline">
                {b.title}
              </Link>
              <p className="text-zinc-600 dark:text-zinc-400">
                {b.indicator_name} · Created {formatDate(b.created_at)}, last saved{" "}
                {formatDate(b.updated_at)}
              </p>
            </div>
            <button
              type="button"
              aria-label={`Delete ${b.title}`}
              disabled={remove.isPending}
              onClick={() => {
                if (window.confirm(`Delete “${b.title}”? This cannot be undone.`)) {
                  remove.mutate(b.id);
                }
              }}
              className="shrink-0 rounded border border-zinc-300 px-2 py-1 hover:border-zinc-500 dark:border-zinc-700"
            >
              Delete
            </button>
          </li>
        ))}
      </ul>
    </>
  );
}
