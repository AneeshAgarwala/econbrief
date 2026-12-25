import type { Reference } from "@/lib/api/client";

/** Says that curated text has not been checked against its sources yet (GUID-3). */
export function AwaitingReview() {
  return (
    <p className="rounded border border-amber-300 bg-amber-50 p-3 text-sm text-amber-900">
      Draft. This text has not yet been reviewed against its official sources.
    </p>
  );
}

/** Links to the official pages that curated text draws on (GUID-4). */
export function References({ references }: { references: Reference[] }) {
  return (
    <ul className="flex flex-col gap-1 text-sm">
      {references.map((r) => (
        <li key={r.url}>
          <a href={r.url} className="underline underline-offset-2" rel="noopener noreferrer">
            {r.title}
          </a>{" "}
          <span className="text-zinc-600 dark:text-zinc-400">
            {r.publisher}
            {r.archive_url && (
              <>
                {" · "}
                <a
                  href={r.archive_url}
                  className="underline underline-offset-2"
                  rel="noopener noreferrer"
                  aria-label={`Archived copy of ${r.title}`}
                >
                  Archived copy
                </a>
              </>
            )}
          </span>
        </li>
      ))}
    </ul>
  );
}
