import { ComparisonList } from "@/components/ComparisonList";
import { KeyFigures } from "@/components/KeyFigures";
import { RateLandscape } from "@/components/RateLandscape";
import { SearchForm } from "@/components/SearchForm";
import { ThemeList } from "@/components/ThemeList";

export default function Home() {
  return (
    <main className="flex w-full flex-1 flex-col">
      <div className="on-olive olive-gradient overflow-hidden">
        <header className="mx-auto grid w-full max-w-6xl items-end gap-x-12 gap-y-6 px-6 pt-12 pb-10 lg:grid-cols-[3fr_2fr]">
          <h1 className="font-display text-4xl leading-[1.1] font-semibold tracking-tight text-balance sm:text-5xl lg:text-6xl">
            From economic data to research insight.
          </h1>
          <div className="flex flex-col gap-5">
            <p className="text-muted">
              Australian economic indicators from the Australian Bureau of Statistics (ABS) and the
              Reserve Bank of Australia (RBA).
            </p>
            <SearchForm />
          </div>
        </header>
        <RateLandscape />
      </div>
      <div className="mx-auto flex w-full max-w-6xl flex-col gap-14 px-6 py-12">
        <KeyFigures />
        <div className="grid gap-x-10 gap-y-14 md:grid-cols-2">
          <section aria-labelledby="themes-heading" className="flex flex-col gap-4">
            <h2 id="themes-heading" className="font-display text-xl font-semibold">
              Browse by theme
            </h2>
            <ThemeList />
          </section>
          <section aria-labelledby="comparisons-heading" className="flex flex-col gap-4">
            <h2 id="comparisons-heading" className="font-display text-xl font-semibold">
              Common comparisons
            </h2>
            <ComparisonList />
          </section>
        </div>
      </div>
    </main>
  );
}
