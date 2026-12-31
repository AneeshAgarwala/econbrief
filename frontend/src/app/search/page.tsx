import type { Metadata } from "next";
import { Suspense } from "react";

import { Loading } from "@/components/QueryStatus";
import { SearchForm } from "@/components/SearchForm";
import { SearchView } from "@/components/SearchView";

function firstValue(value: string | string[] | undefined): string {
  return (Array.isArray(value) ? value[0] : value) ?? "";
}

export const metadata: Metadata = { title: "Search" };

export default function SearchPage({ searchParams }: PageProps<"/search">) {
  return (
    <main className="mx-auto flex w-full max-w-6xl flex-1 flex-col gap-6 px-6 py-10">
      <h1 className="font-display text-3xl font-semibold tracking-tight">Search indicators</h1>
      <Suspense fallback={<Loading label="results" />}>
        {searchParams.then((sp) => {
          const q = firstValue(sp.q);
          return (
            <>
              <SearchForm key={q} defaultValue={q} />
              <SearchView query={q} />
            </>
          );
        })}
      </Suspense>
    </main>
  );
}
