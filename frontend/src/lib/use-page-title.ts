import { useEffect } from "react";

/**
 * Name the browser tab after what the page shows. The name comes from the API in the
 * browser, so it is not known when Next.js renders the page's static metadata.
 */
export function usePageTitle(name: string | undefined) {
  useEffect(() => {
    if (name) document.title = `${name} | EconBrief`;
  }, [name]);
}
