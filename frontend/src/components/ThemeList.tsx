"use client";

import Link from "next/link";

import { useThemes } from "@/lib/api/queries";

import { ErrorMessage, Loading } from "./QueryStatus";
import { ThemeIcon } from "./ThemeIcon";

/** From dark to light olive, all dark enough for white text. */
const SHADES = [
  "from-[#262d10] to-[#424e18]",
  "from-[#333d14] to-[#4f5c1a]",
  "from-[#3f4a17] to-[#5a681c]",
  "from-[#4a561a] to-[#66751f]",
];

export function ThemeList() {
  const { data, error, isPending } = useThemes();
  if (isPending) return <Loading label="themes" />;
  if (error) return <ErrorMessage error={error} />;
  return (
    <ul className="grid flex-1 gap-3 sm:grid-cols-2">
      {data.map((theme, i) => (
        <li key={theme.id}>
          <Link
            href={`/themes/${theme.id}`}
            className={`on-olive group flex h-full min-h-40 flex-col gap-1 rounded-xl bg-linear-to-br p-5 ${SHADES[i % SHADES.length]}`}
          >
            <ThemeIcon themeId={theme.id} className="mb-auto size-8 text-brand" />
            <span className="mt-6 font-display text-lg leading-snug font-semibold group-hover:underline">
              {theme.name}
            </span>
            <span className="text-sm text-ink">
              {theme.indicator_count} {theme.indicator_count === 1 ? "indicator" : "indicators"}
            </span>
          </Link>
        </li>
      ))}
    </ul>
  );
}
