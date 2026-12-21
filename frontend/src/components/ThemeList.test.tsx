import { screen } from "@testing-library/react";

import { mockFetch, renderWithClient } from "@/test/render";

import { ThemeList } from "./ThemeList";

afterEach(() => vi.unstubAllGlobals());

describe("ThemeList", () => {
  it("links to each theme with its indicator count", async () => {
    mockFetch({
      "/themes": [
        { id: "inflation", name: "Inflation and prices", indicator_count: 7 },
        { id: "solo", name: "A single-indicator theme", indicator_count: 1 },
      ],
    });
    renderWithClient(<ThemeList />);

    expect(screen.getByRole("status")).toHaveTextContent("Loading themes");
    const link = await screen.findByRole("link", { name: /Inflation and prices/ });
    expect(link).toHaveAttribute("href", "/themes/inflation");
    expect(link).toHaveTextContent("7 indicators");
    expect(screen.getByText("1 indicator")).toBeInTheDocument();
  });

  it("shows an error when the API fails", async () => {
    mockFetch({ "/themes": { status: 500, body: { detail: "Database unavailable" } } });
    renderWithClient(<ThemeList />);

    expect(await screen.findByRole("alert")).toHaveTextContent("Database unavailable");
  });
});
