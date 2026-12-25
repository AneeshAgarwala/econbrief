import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render } from "@testing-library/react";
import type { ReactElement } from "react";

/** Render with a fresh query client that does not retry. */
export function renderWithClient(ui: ReactElement) {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(<QueryClientProvider client={client}>{ui}</QueryClientProvider>);
}

/**
 * Replace fetch with responses keyed by URL path (with query string, or path alone).
 * Requests other than GET are keyed by method and path, e.g. "POST /briefs".
 * A route value is the JSON body, or `{ status, body }` for another status.
 */
export function mockFetch(routes: Record<string, unknown>) {
  const fetchMock = vi.fn((input: RequestInfo | URL, init?: RequestInit) => {
    const url = new URL(input instanceof Request ? input.url : input.toString());
    const key = `${url.pathname}${url.search}`;
    const method = init?.method;
    const match = method ? routes[`${method} ${key}`] : (routes[key] ?? routes[url.pathname]);
    if (match === undefined) return Promise.resolve(new Response("{}", { status: 404 }));
    const { status, body } =
      typeof match === "object" && match !== null && "status" in match
        ? (match as { status: number; body: unknown })
        : { status: 200, body: match };
    return Promise.resolve(new Response(status === 204 ? null : JSON.stringify(body), { status }));
  });
  vi.stubGlobal("fetch", fetchMock);
  return fetchMock;
}
