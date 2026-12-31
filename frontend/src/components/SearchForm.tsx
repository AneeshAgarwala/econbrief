import Form from "next/form";

type Props = {
  defaultValue?: string;
  /** Differs between forms, as Next.js keeps earlier pages in the document. */
  id?: string;
  /** For the page header: smaller, and submitted with Enter. */
  compact?: boolean;
};

export function SearchForm({ defaultValue = "", id = "search-q", compact = false }: Props) {
  return (
    <Form action="/search" role="search" className="flex w-full gap-2">
      <label htmlFor={id} className="sr-only">
        Search indicators
      </label>
      <input
        id={id}
        name="q"
        type="search"
        required
        maxLength={100}
        defaultValue={defaultValue}
        placeholder={compact ? "Search indicators" : "e.g. inflation, CPI, jobs"}
        className={`min-w-0 flex-1 rounded border border-control bg-paper text-ink placeholder:text-muted ${compact ? "px-3 py-1 text-sm" : "px-3 py-2"}`}
      />
      <button
        type="submit"
        className={
          compact
            ? "sr-only focus:not-sr-only"
            : "rounded bg-brand px-4 py-2 font-medium text-on-brand hover:bg-brand-dark"
        }
      >
        Search
      </button>
    </Form>
  );
}
