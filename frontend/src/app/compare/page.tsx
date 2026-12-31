import type { Metadata } from "next";
import { Suspense } from "react";

import { CompareView } from "@/components/CompareView";
import { Loading } from "@/components/QueryStatus";

export const metadata: Metadata = { title: "Compare series" };

export default function ComparePage() {
  return (
    <main className="mx-auto flex w-full max-w-6xl flex-1 flex-col gap-6 px-6 py-10">
      <h1 className="font-display text-3xl font-semibold tracking-tight">Compare series</h1>
      <p className="text-sm text-muted">
        Choose two or more series of the same type and seasonal adjustment.
      </p>
      <Suspense fallback={<Loading label="series" />}>
        <CompareView />
      </Suspense>
    </main>
  );
}
