import type { Metadata } from "next";
import { Suspense } from "react";

import { BriefView } from "@/components/BriefView";
import { Loading } from "@/components/QueryStatus";

export const metadata: Metadata = { title: "Brief" };

export default function BriefPage({ params }: PageProps<"/briefs/[id]">) {
  return (
    <main className="mx-auto flex w-full max-w-6xl flex-1 flex-col gap-6 px-6 py-10 print:max-w-none print:p-0">
      <Suspense fallback={<Loading label="brief" />}>
        {params.then(({ id }) => (
          <BriefView briefId={id} />
        ))}
      </Suspense>
    </main>
  );
}
