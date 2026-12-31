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
          className="rounded bg-brand px-4 py-2 font-medium text-on-brand hover:bg-brand-dark disabled:opacity-60"
        >
          {isPending ? "Creating…" : "Create brief"}
        </button>
        <span className="text-muted">
          Starts a write-up from this chart, with its notes and sources filled in.
        </span>
      </div>
      {error && <ErrorMessage error={error} />}
    </div>
  );
}
