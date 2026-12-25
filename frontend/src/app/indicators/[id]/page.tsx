import type { Metadata } from "next";
import { Suspense } from "react";

import { IndicatorView } from "@/components/IndicatorView";
import { Loading } from "@/components/QueryStatus";

export const metadata: Metadata = { title: "Indicator" };

export default function IndicatorPage({ params }: PageProps<"/indicators/[id]">) {
  return (
    <main className="mx-auto flex w-full max-w-3xl flex-1 flex-col gap-4 px-6 py-12">
      <Suspense fallback={<Loading label="indicator" />}>
        {params.then(({ id }) => (
          <IndicatorView indicatorId={id} />
        ))}
      </Suspense>
    </main>
  );
}
