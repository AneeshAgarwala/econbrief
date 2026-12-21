import Form from "next/form";

export function SearchForm({ defaultValue = "" }: { defaultValue?: string }) {
  return (
    <Form action="/search" role="search" className="flex w-full gap-2">
      <label htmlFor="search-q" className="sr-only">
        Search indicators
      </label>
      <input
        id="search-q"
        name="q"
        type="search"
        required
        maxLength={100}
        defaultValue={defaultValue}
        placeholder="Search indicators, e.g. inflation, CPI, jobs"
        className="min-w-0 flex-1 rounded border border-zinc-300 px-3 py-2 text-sm dark:border-zinc-700 dark:bg-zinc-900"
      />
      <button
        type="submit"
        className="rounded bg-zinc-900 px-4 py-2 text-sm font-medium text-white hover:bg-zinc-700 dark:bg-zinc-100 dark:text-zinc-900"
      >
        Search
      </button>
    </Form>
  );
}
