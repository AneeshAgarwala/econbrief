import { act, render, screen } from "@testing-library/react";

import { Providers } from "@/components/Providers";
import { comparisonDetail, unemployment, unemploymentDetail } from "@/test/data";
import { mockFetch } from "@/test/render";

import ComparePage from "./compare/page";
import ComparisonPage from "./comparisons/[id]/page";
import ComparisonsPage from "./comparisons/page";
import IndicatorPage from "./indicators/[id]/page";
import SearchPage from "./search/page";
import ThemePage from "./themes/[id]/page";

vi.mock("next/form", () => ({
  default: (props: React.ComponentProps<"form">) => <form {...props} />,
}));

afterEach(() => vi.unstubAllGlobals());

async function renderPage(ui: React.ReactElement) {
  await act(() => {
    render(<Providers>{ui}</Providers>);
    return Promise.resolve();
  });
}

describe("route pages", () => {
  it("theme page loads the theme named in the URL", async () => {
    mockFetch({
      "/themes/labour": { id: "labour", name: "Employment and the labour market", indicators: [] },
    });
    await renderPage(
      <ThemePage params={Promise.resolve({ id: "labour" })} searchParams={Promise.resolve({})} />,
    );

    expect(await screen.findByRole("heading", { level: 1 })).toHaveTextContent(
      "Employment and the labour market",
    );
  });

  it("indicator page loads the indicator named in the URL", async () => {
    mockFetch({ "/indicators/unemployment-rate": unemploymentDetail });
    await renderPage(
      <IndicatorPage
        params={Promise.resolve({ id: "unemployment-rate" })}
        searchParams={Promise.resolve({})}
      />,
    );

    expect(await screen.findByRole("heading", { level: 1 })).toHaveTextContent("Unemployment rate");
    expect(document.title).toBe("Unemployment rate | EconBrief");
  });

  it("comparison page loads the comparison named in the URL", async () => {
    mockFetch({ "/comparisons/synthetic-comparison": comparisonDetail });
    await renderPage(
      <ComparisonPage
        params={Promise.resolve({ id: "synthetic-comparison" })}
        searchParams={Promise.resolve({})}
      />,
    );

    expect(await screen.findByRole("heading", { level: 1 })).toHaveTextContent(
      "Synthetic index vs unemployment rate",
    );
  });

  it("comparisons page lists every predefined comparison", async () => {
    mockFetch({ "/comparisons": [{ id: "a-vs-b", name: "A vs B", labels: ["A", "B"] }] });
    await renderPage(<ComparisonsPage />);

    expect(await screen.findByRole("link", { name: "A vs B" })).toHaveAttribute(
      "href",
      "/comparisons/a-vs-b",
    );
  });

  it("compare page lists the series to choose from", async () => {
    mockFetch({ "/series": [] });
    await renderPage(<ComparePage />);

    expect(screen.getByRole("heading", { level: 1 })).toHaveTextContent("Compare series");
    expect(await screen.findByText("0 of 0 series")).toBeInTheDocument();
  });

  it("search page searches for the q parameter and keeps it in the box", async () => {
    mockFetch({ "/indicators/search?q=jobs": { query: "jobs", results: [unemployment] } });
    await renderPage(
      <SearchPage
        params={Promise.resolve({})}
        searchParams={Promise.resolve({ q: ["jobs", "x"] })}
      />,
    );

    expect(await screen.findByText("1 indicator matches “jobs”")).toBeInTheDocument();
    expect(screen.getByRole("searchbox")).toHaveValue("jobs");
  });

  it("search page without a query asks for one", async () => {
    mockFetch({});
    await renderPage(
      <SearchPage params={Promise.resolve({})} searchParams={Promise.resolve({})} />,
    );

    expect(await screen.findByText("Enter a word to search for.")).toBeInTheDocument();
  });
});
