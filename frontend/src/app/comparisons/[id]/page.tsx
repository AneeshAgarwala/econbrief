import type { Metadata } from "next";
import { Suspense } from "react";

import { ComparisonPageView } from "@/components/ComparisonPageView";
import { Loading } from "@/components/QueryStatus";

export const metadata: Metadata = { title: "Comparison" };

export default function ComparisonPage({ params }: PageProps<"/comparisons/[id]">) {
  return (
    <main className="mx-auto flex w-full max-w-6xl flex-1 flex-col gap-6 px-6 py-10">
      <Suspense fallback={<Loading label="comparison" />}>
        {params.then(({ id }) => (
          <ComparisonPageView comparisonId={id} />
        ))}
      </Suspense>
    </main>
  );
}
