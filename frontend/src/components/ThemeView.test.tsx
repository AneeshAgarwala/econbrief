import { screen, within } from "@testing-library/react";

import { employment, unemployment } from "@/test/data";
import { mockFetch, renderWithClient } from "@/test/render";

import { ThemeView } from "./ThemeView";

afterEach(() => vi.unstubAllGlobals());

describe("ThemeView", () => {
  it("lists indicators with latest value and period", async () => {
    mockFetch({
      "/themes/labour": {
        id: "labour",
        name: "Employment and the labour market",
        indicators: [unemployment, employment],
      },
    });
    renderWithClient(<ThemeView themeId="labour" />);

    expect(await screen.findByRole("heading", { level: 1 })).toHaveTextContent(
      "Employment and the labour market",
    );
    const row = screen.getByRole("link", { name: "Unemployment rate" }).closest("tr")!;
    expect(within(row).getByText("4.3%")).toBeInTheDocument();
    expect(within(row).getByText("February 2026")).toBeInTheDocument();
    expect(within(row).getByText("Rate, seasonally adjusted")).toBeInTheDocument();
    const empty = screen.getByRole("link", { name: "Employed persons" }).closest("tr")!;
    expect(within(empty).getByText("No data yet")).toBeInTheDocument();
  });

  it("shows the API's message for an unknown theme", async () => {
    mockFetch({ "/themes/nope": { status: 404, body: { detail: "No theme with ID 'nope'" } } });
    renderWithClient(<ThemeView themeId="nope" />);

    expect(await screen.findByRole("alert")).toHaveTextContent("No theme with ID 'nope'");
  });
});
