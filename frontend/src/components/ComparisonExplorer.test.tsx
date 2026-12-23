import { fireEvent, screen, within } from "@testing-library/react";

import { comparisonData, comparisonDetail, twoRows } from "@/test/data";
import { mockFetch, renderWithClient } from "@/test/render";

import { ComparisonExplorer } from "./ComparisonExplorer";
import { ComparisonPageView } from "./ComparisonPageView";

vi.mock("./SeriesChart", () => ({
  SeriesChart: ({ spec }: { spec: { description: string } }) => (
    <div role="img" aria-label={spec.description} />
  ),
}));

afterEach(() => vi.unstubAllGlobals());

const BASE = "/comparisons/synthetic-comparison/observations";
const [shared, dual] = comparisonDetail.views as [
  (typeof comparisonDetail.views)[number],
  (typeof comparisonDetail.views)[number],
];

describe("ComparisonExplorer", () => {
  it("opens on the shared period with the chart and each series' table", async () => {
    const fetchMock = mockFetch({
      [`${BASE}?view=published&start=2021-01-01`]: comparisonData(shared, twoRows),
    });
    renderWithClient(<ComparisonExplorer comparison={comparisonDetail} />);

    expect(
      await screen.findByRole("img", { name: "Synthetic comparison chart (published)" }),
    ).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Shared period" })).toHaveAttribute(
      "aria-pressed",
      "true",
    );
    expect(screen.getByText(/shown at its own frequency/)).toBeInTheDocument();
    expect(screen.queryByRole("note")).not.toBeInTheDocument();
    expect(screen.getAllByRole("table")).toHaveLength(2);
    expect(screen.getByRole("link", { name: "Download CSV: Synthetic index" })).toHaveAttribute(
      "href",
      "http://127.0.0.1:8000/series/synthetic-index-q/observations.csv?start=2021-01-01",
    );
    expect(fetchMock).toHaveBeenCalledWith(
      new URL(`http://127.0.0.1:8000${BASE}?view=published&start=2021-01-01`),
    );
  });

  it("shows a warning with the two-axis view and links CSVs to the shown transformation", async () => {
    mockFetch({
      [`${BASE}?view=published&start=2021-01-01`]: comparisonData(shared, twoRows),
      [`${BASE}?view=levels&start=2021-01-01`]: comparisonData(dual, twoRows),
    });
    renderWithClient(<ComparisonExplorer comparison={comparisonDetail} />);
    await screen.findByRole("img", { name: "Synthetic comparison chart (published)" });

    fireEvent.click(screen.getByRole("button", { name: "Levels, two axes" }));

    expect(
      await screen.findByRole("img", { name: "Synthetic comparison chart (levels)" }),
    ).toBeInTheDocument();
    expect(screen.getByRole("note")).toHaveTextContent("each has its own axis");
    expect(screen.getByText("Calculated by EconBrief from the published values.")).toBeVisible();
    expect(screen.getByRole("link", { name: "Download CSV: Unemployment rate" })).toHaveAttribute(
      "href",
      "http://127.0.0.1:8000/series/unemployment-rate-sa/observations.csv?start=2021-01-01&transform=pct_change_year",
    );
  });

  it("uses monthly presets and a custom range", async () => {
    const fetchMock = mockFetch({
      [`${BASE}?view=published&start=2021-01-01`]: comparisonData(shared, twoRows),
      [`${BASE}?view=published&start=2021-03-01`]: comparisonData(shared, twoRows.slice(1)),
      [`${BASE}?view=published`]: comparisonData(shared, twoRows),
      [`${BASE}?view=published&start=2026-01-01&end=2026-01-01`]: comparisonData(
        shared,
        twoRows.slice(0, 1),
      ),
    });
    renderWithClient(<ComparisonExplorer comparison={comparisonDetail} />);
    await screen.findAllByRole("table");

    fireEvent.click(screen.getByRole("button", { name: "5 years" }));
    expect(await screen.findAllByText(/1 period\)/)).toHaveLength(2);

    fireEvent.click(screen.getByRole("button", { name: "All" }));
    await screen.findAllByText(/2 periods\)/);
    fireEvent.click(screen.getByRole("button", { name: "Custom" }));
    expect(screen.getByLabelText("To")).toHaveValue("2026-02");
    fireEvent.change(screen.getByLabelText("From"), { target: { value: "2026-01" } });
    fireEvent.change(screen.getByLabelText("To"), { target: { value: "2026-01" } });

    expect(await screen.findAllByText(/1 period\)/)).toHaveLength(2);
    expect(fetchMock).toHaveBeenCalledWith(
      new URL(`http://127.0.0.1:8000${BASE}?view=published&start=2026-01-01&end=2026-01-01`),
    );
  });

  it("says when the range has no observations, and shows API errors", async () => {
    mockFetch({ [`${BASE}?view=published&start=2021-01-01`]: comparisonData(shared, []) });
    const { unmount } = renderWithClient(<ComparisonExplorer comparison={comparisonDetail} />);
    expect(await screen.findByText(/There are no observations in this range/)).toBeInTheDocument();
    unmount();

    mockFetch({
      [BASE]: {
        status: 422,
        body: { detail: "The start date must be on or before the end date." },
      },
    });
    renderWithClient(<ComparisonExplorer comparison={comparisonDetail} />);
    expect(await screen.findByRole("alert")).toHaveTextContent("The start date must be");
  });

  it("renders nothing without views", () => {
    mockFetch({});
    const { container } = renderWithClient(
      <ComparisonExplorer comparison={{ ...comparisonDetail, views: [] }} />,
    );
    expect(container).toBeEmptyDOMElement();
  });
});

describe("ComparisonPageView", () => {
  it("names the comparison and links each indicator once", async () => {
    mockFetch({
      "/comparisons/synthetic-comparison": comparisonDetail,
      [`${BASE}?view=published&start=2021-01-01`]: comparisonData(shared, twoRows),
    });
    renderWithClient(<ComparisonPageView comparisonId="synthetic-comparison" />);

    expect(await screen.findByRole("heading", { level: 1 })).toHaveTextContent(
      "Synthetic index vs unemployment rate",
    );
    const links = within(screen.getByText(/Indicators:/)).getAllByRole("link");
    expect(links.map((l) => l.getAttribute("href"))).toEqual([
      "/indicators/synthetic-index",
      "/indicators/unemployment-rate",
    ]);
  });

  it("shows an error for an unknown comparison", async () => {
    mockFetch({
      "/comparisons/nope": { status: 404, body: { detail: "No comparison with ID 'nope'" } },
    });
    renderWithClient(<ComparisonPageView comparisonId="nope" />);

    expect(await screen.findByRole("alert")).toHaveTextContent("No comparison with ID 'nope'");
  });
});
