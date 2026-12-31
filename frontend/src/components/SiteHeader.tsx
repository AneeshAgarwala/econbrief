"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { Suspense } from "react";

import { Logo } from "./Logo";
import { SearchForm } from "./SearchForm";

const PAGES = [
  { href: "/comparisons", label: "Comparisons" },
  { href: "/compare", label: "Compare" },
  { href: "/briefs", label: "Briefs" },
];

/** Pages with a search box of their own. */
const HAS_SEARCH = ["/", "/search"];

function Navigation({ pathname }: { pathname: string | null }) {
  return (
    <>
      <nav aria-label="Main" className="flex gap-6 text-sm">
        {PAGES.map(({ href, label }) => {
          const current = pathname === href || pathname?.startsWith(`${href}/`);
          return (
            <Link
              key={href}
              href={href}
              aria-current={current ? (pathname === href ? "page" : "true") : undefined}
              className="py-1 text-muted hover:text-ink aria-[current]:font-medium aria-[current]:text-brand aria-[current]:underline aria-[current]:decoration-2 aria-[current]:underline-offset-8"
            >
              {label}
            </Link>
          );
        })}
      </nav>
      {pathname !== null && !HAS_SEARCH.includes(pathname) && (
        <div className="hidden w-60 md:block">
          <SearchForm id="header-search" compact />
        </div>
      )}
    </>
  );
}

function CurrentNavigation() {
  return <Navigation pathname={usePathname()} />;
}

export function SiteHeader() {
  return (
    <header className="on-olive olive-gradient print:hidden">
      <div className="mx-auto flex w-full max-w-6xl flex-wrap items-center gap-x-8 gap-y-2 px-6 py-3">
        <Link href="/" className="mr-auto">
          <Logo />
        </Link>
        {/* The path of a page such as /indicators/[id] is not known when it is prerendered. */}
        <Suspense fallback={<Navigation pathname={null} />}>
          <CurrentNavigation />
        </Suspense>
      </div>
    </header>
  );
}
