"use client";

import Link from "next/link";

import { useComparison } from "@/lib/api/queries";
import { usePageTitle } from "@/lib/use-page-title";

import { ComparisonExplorer } from "./ComparisonExplorer";
import { AwaitingReview, References } from "./References";
import { ErrorMessage, Loading } from "./QueryStatus";

export function ComparisonPageView({ comparisonId }: { comparisonId: string }) {
  const { data, error, isPending } = useComparison(comparisonId);
  usePageTitle(data?.name);
  if (isPending) return <Loading label="comparison" />;
  if (error) return <ErrorMessage error={error} />;

  // Every indicator in any view, once each, in order.
  const indicators = [
    ...new Map(data.views.flatMap((v) => v.members).map((m) => [m.indicator_id, m.indicator_name])),
  ];
  return (
    <>
      <nav aria-label="Breadcrumb" className="text-sm text-zinc-600 dark:text-zinc-400">
        <Link href="/comparisons" className="hover:underline">
          Comparisons
        </Link>
      </nav>
      <h1 className="text-2xl font-semibold tracking-tight">{data.name}</h1>
      <p className="text-sm text-zinc-600 dark:text-zinc-400">
        Indicators:{" "}
        {indicators.map(([id, name], i) => (
          <span key={id}>
            {i > 0 && ", "}
            <Link href={`/indicators/${id}`} className="underline underline-offset-2">
              {name}
            </Link>
          </span>
        ))}
      </p>
      <section aria-labelledby="context-heading" className="flex flex-col gap-2">
        <h2 id="context-heading" className="text-lg font-semibold">
          Why these are compared
        </h2>
        {data.awaiting_review && <AwaitingReview />}
        <p className="text-zinc-700 dark:text-zinc-300">{data.context_note}</p>
      </section>
      <ComparisonExplorer comparison={data} />
      <section aria-labelledby="references-heading" className="flex flex-col gap-2">
        <h2 id="references-heading" className="text-lg font-semibold">
          Official notes
        </h2>
        <References references={data.references} />
      </section>
    </>
  );
}
