import type { Metadata } from "next";
import { Suspense } from "react";

import { CompareView } from "@/components/CompareView";
import { Loading } from "@/components/QueryStatus";

export const metadata: Metadata = { title: "Compare series" };

export default function ComparePage() {
  return (
    <main className="mx-auto flex w-full max-w-6xl flex-1 flex-col gap-4 px-6 py-12">
      <h1 className="text-2xl font-semibold tracking-tight">Compare series</h1>
      <p className="text-sm text-zinc-600 dark:text-zinc-400">
        Choose two to four series of the same type and seasonal adjustment.
      </p>
      <Suspense fallback={<Loading label="series" />}>
        <CompareView />
      </Suspense>
    </main>
  );
}
