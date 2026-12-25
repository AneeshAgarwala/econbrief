import { ComparisonList } from "@/components/ComparisonList";
import { KeyFigures } from "@/components/KeyFigures";
import { SearchForm } from "@/components/SearchForm";
import { ThemeList } from "@/components/ThemeList";

export default function Home() {
  return (
    <main className="mx-auto flex w-full max-w-3xl flex-1 flex-col gap-8 px-6 py-16">
      <header className="flex flex-col gap-2">
        <h1 className="text-4xl font-semibold tracking-tight">EconBrief</h1>
        <p className="text-lg text-zinc-600 dark:text-zinc-400">
          From economic data to research insight.
        </p>
        <p className="text-sm text-zinc-600 dark:text-zinc-400">
          Australian economic indicators from the Australian Bureau of Statistics (ABS) and the
          Reserve Bank of Australia (RBA).
        </p>
      </header>
      <SearchForm />
      <KeyFigures />
      <section aria-labelledby="themes-heading" className="flex flex-col gap-3">
        <h2 id="themes-heading" className="text-lg font-semibold">
          Browse by theme
        </h2>
        <ThemeList />
      </section>
      <section aria-labelledby="comparisons-heading" className="flex flex-col gap-3">
        <h2 id="comparisons-heading" className="text-lg font-semibold">
          Common comparisons
        </h2>
        <ComparisonList />
      </section>
    </main>
  );
}
