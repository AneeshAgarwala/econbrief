"use client";

import Link from "next/link";

import { useTheme } from "@/lib/api/queries";
import { usePageTitle } from "@/lib/use-page-title";

import { IndicatorTable } from "./IndicatorTable";
import { ErrorMessage, Loading } from "./QueryStatus";
import { ThemeIcon } from "./ThemeIcon";

export function ThemeView({ themeId }: { themeId: string }) {
  const { data, error, isPending } = useTheme(themeId);
  usePageTitle(data?.name);
  if (isPending) return <Loading label="indicators" />;
  if (error) return <ErrorMessage error={error} />;
  return (
    <>
      <nav aria-label="Breadcrumb" className="text-sm text-muted">
        <Link href="/" className="hover:underline">
          Themes
        </Link>
      </nav>
      <h1 className="flex items-center gap-3 font-display text-3xl font-semibold tracking-tight">
        <ThemeIcon themeId={data.id} className="size-9 text-brand" />
        {data.name}
      </h1>
      <IndicatorTable indicators={data.indicators} />
    </>
  );
}
