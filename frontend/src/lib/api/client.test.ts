import { mockFetch } from "@/test/render";

import { ApiError, apiGet } from "./client";

afterEach(() => vi.unstubAllGlobals());

describe("apiGet", () => {
  it("returns JSON and sends query parameters", async () => {
    const fetchMock = mockFetch({
      "/indicators/search?q=cash+rate": { query: "cash rate", results: [] },
    });

    await expect(apiGet("/indicators/search", { q: "cash rate" })).resolves.toEqual({
      query: "cash rate",
      results: [],
    });
    expect(fetchMock).toHaveBeenCalledOnce();
  });

  it("uses the API's error detail", async () => {
    mockFetch({ "/themes/x": { status: 404, body: { detail: "No theme with ID 'x'" } } });

    await expect(apiGet("/themes/x")).rejects.toEqual(new ApiError("No theme with ID 'x'", 404));
  });

  it("falls back to a generic message when the error body has no detail", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn(() => Promise.resolve(new Response("oops", { status: 500 }))),
    );

    const error = await apiGet("/themes").catch((e: unknown) => e);
    expect(error).toBeInstanceOf(ApiError);
    expect((error as ApiError).message).toBe("The API returned an error (HTTP 500).");
    expect((error as ApiError).status).toBe(500);
  });

  it("explains when the API cannot be reached", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn(() => Promise.reject(new TypeError("Failed to fetch"))),
    );

    const error = await apiGet("/themes").catch((e: unknown) => e);
    expect(error).toBeInstanceOf(ApiError);
    expect((error as ApiError).status).toBeNull();
    expect((error as ApiError).message).toContain("could not be reached");
  });
});
