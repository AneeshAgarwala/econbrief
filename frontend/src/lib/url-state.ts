import { useSearchParams } from "next/navigation";

/**
 * View choices kept in the URL, so that a view can be bookmarked, shared and reloaded.
 * Defaults are left out: setting a parameter to null removes it. Values come from the
 * address bar, so check them before use.
 */
export function useUrlState() {
  const params = useSearchParams();

  function update(changes: Record<string, string | null>) {
    const next = new URLSearchParams(window.location.search);
    for (const [key, value] of Object.entries(changes)) {
      if (value === null) next.delete(key);
      else next.set(key, value);
    }
    const query = next.toString();
    window.history.replaceState(null, "", `${window.location.pathname}${query && `?${query}`}`);
  }

  return [params, update] as const;
}
