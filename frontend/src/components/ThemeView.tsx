"use client";

import Link from "next/link";

import { useTheme } from "@/lib/api/queries";
import { usePageTitle } from "@/lib/use-page-title";

import { IndicatorTable } from "./IndicatorTable";
import { ErrorMessage, Loading } from "./QueryStatus";

export function ThemeView({ themeId }: { themeId: string }) {
  const { data, error, isPending } = useTheme(themeId);
  usePageTitle(data?.name);
  if (isPending) return <Loading label="indicators" />;
  if (error) return <ErrorMessage error={error} />;
  return (
    <>
      <nav aria-label="Breadcrumb" className="text-sm text-zinc-600 dark:text-zinc-400">
        <Link href="/" className="hover:underline">
          Themes
        </Link>
      </nav>
      <h1 className="text-2xl font-semibold tracking-tight">{data.name}</h1>
      <IndicatorTable indicators={data.indicators} />
    </>
  );
}
