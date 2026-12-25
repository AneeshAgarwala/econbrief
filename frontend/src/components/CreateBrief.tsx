"use client";

import { useRouter } from "next/navigation";

import type { BriefCreate, BriefFromComparison } from "@/lib/api/client";
import { useCreateBrief } from "@/lib/api/queries";

import { ErrorMessage } from "./QueryStatus";

/** Make a brief from the view shown and open it (Spec.md BRIEF-1). */
export function CreateBrief({ view }: { view: BriefCreate | BriefFromComparison }) {
  const router = useRouter();
  const { mutate, isPending, error } = useCreateBrief();
  return (
    <div className="flex flex-col gap-2">
      <div className="flex flex-wrap items-center gap-3 text-sm">
        <button
          type="button"
          disabled={isPending}
          onClick={() => mutate(view, { onSuccess: (b) => router.push(`/briefs/${b.id}`) })}
          className="rounded bg-zinc-900 px-4 py-2 font-medium text-white hover:bg-zinc-700 disabled:opacity-60 dark:bg-zinc-100 dark:text-zinc-900"
        >
          {isPending ? "Creating…" : "Create brief"}
        </button>
        <span className="text-zinc-600 dark:text-zinc-400">
          Starts a write-up from this chart, with its notes and sources filled in.
        </span>
      </div>
      {error && <ErrorMessage error={error} />}
    </div>
  );
}
