import type { Metadata } from "next";
import Link from "next/link";

import { ComparisonList } from "@/components/ComparisonList";

export const metadata: Metadata = { title: "Comparisons" };

export default function ComparisonsPage() {
  return (
    <main className="mx-auto flex w-full max-w-6xl flex-1 flex-col gap-6 px-6 py-10">
      <h1 className="font-display text-3xl font-semibold tracking-tight">Comparisons</h1>
      <p className="text-sm text-muted">
        Indicators that are commonly read together, with notes on how to compare them. To choose
        your own, go to{" "}
        <Link href="/compare" className="underline underline-offset-2">
          Compare series
        </Link>
        .
      </p>
      <ComparisonList />
    </main>
  );
}
