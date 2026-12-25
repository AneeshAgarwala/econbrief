import { fireEvent, screen, within } from "@testing-library/react";

import type { SeriesInfo } from "@/lib/api/client";
import { indexSeries, observationsFor, saSeries, trendSeries, twoRows } from "@/test/data";
import { mockFetch, renderWithClient } from "@/test/render";

import { SeriesExplorer } from "./SeriesExplorer";

vi.mock("./SeriesChart", () => ({
  SeriesChart: ({ spec }: { spec: { description: string } }) => (
    <div role="img" aria-label={spec.description} />
  ),
}));

afterEach(() => vi.unstubAllGlobals());

const BASE = "/series/unemployment-rate-sa/observations";

describe("SeriesExplorer", () => {
  it("shows ten years by default with chart, table and CSV link", async () => {
    mockFetch({ [BASE]: observationsFor(saSeries, twoRows) });
    renderWithClient(<SeriesExplorer series={[saSeries, trendSeries]} />);

    expect(
      await screen.findByRole("img", { name: "Synthetic chart of unemployment-rate-sa" }),
    ).toBeInTheDocument();
    expect(screen.getByText("Showing: Rate, %, seasonally adjusted, monthly")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "10 years" })).toHaveAttribute(
      "aria-pressed",
      "true",
    );
    expect(screen.getByText("Data (2 periods)")).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Download CSV" })).toHaveAttribute(
      "href",
      `http://127.0.0.1:8000${BASE}.csv?start=2016-03-01`,
    );
    const rows = within(screen.getByRole("table")).getAllByRole("row");
    expect(within(rows[1]!).getByText("February 2026")).toBeInTheDocument();
    expect(within(rows[1]!).getByText("4.3%")).toBeInTheDocument();
    expect(screen.queryByRole("combobox")).not.toBeInTheDocument();
  });

  it("requests a preset range ending at the latest period", async () => {
    const fetchMock = mockFetch({
      [BASE]: observationsFor(saSeries, twoRows),
      [`${BASE}?start=2021-03-01`]: observationsFor(saSeries, twoRows.slice(1)),
    });
    renderWithClient(<SeriesExplorer series={[saSeries]} />);
    await screen.findByText("Data (2 periods)");

    fireEvent.click(screen.getByRole("button", { name: "5 years" }));

    expect(await screen.findByText("Data (1 period)")).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Download CSV" })).toHaveAttribute(
      "href",
      `http://127.0.0.1:8000${BASE}.csv?start=2021-03-01`,
    );
    expect(fetchMock).toHaveBeenCalledTimes(2);
  });

  it("switches seasonal adjustment and labels the choice", async () => {
    mockFetch({
      [BASE]: observationsFor(saSeries, twoRows),
      "/series/unemployment-rate-trend/observations": observationsFor(trendSeries, twoRows),
    });
    renderWithClient(<SeriesExplorer series={[saSeries, trendSeries]} />);
    await screen.findByText("Data (2 periods)");

    fireEvent.click(screen.getByRole("radio", { name: "Trend" }));

    expect(
      await screen.findByRole("img", { name: "Synthetic chart of unemployment-rate-trend" }),
    ).toBeInTheDocument();
    expect(screen.getByText("Showing: Rate, %, trend, monthly")).toBeInTheDocument();
    expect(screen.getByRole("radio", { name: "Trend" })).toBeChecked();
  });

  it("switches between series views, keeping the adjustment where published", async () => {
    const quarterlySa: SeriesInfo = {
      ...saSeries,
      id: "q-sa",
      measure: "Quarterly average",
      frequency: "Q",
      is_default: false,
      subtitle: "Quarterly average, %, seasonally adjusted, quarterly",
    };
    const quarterlyOrig: SeriesInfo = {
      ...quarterlySa,
      id: "q-orig",
      seasonal_adjustment: "Original",
    };
    mockFetch({
      [BASE]: observationsFor(saSeries, twoRows),
      "/series/q-sa/observations": observationsFor(quarterlySa, twoRows),
      "/series/q-orig/observations": observationsFor(quarterlyOrig, twoRows),
    });
    renderWithClient(
      <SeriesExplorer series={[saSeries, trendSeries, quarterlyOrig, quarterlySa]} />,
    );
    await screen.findByText("Data (2 periods)");

    const select = screen.getByRole("combobox", { name: "Series" });
    expect(
      within(select)
        .getAllByRole("option")
        .map((o) => o.textContent),
    ).toEqual([
      "Unemployment rate: Rate, monthly",
      "Unemployment rate: Quarterly average, quarterly",
    ]);
    fireEvent.change(select, { target: { value: "Unemployment rate|Quarterly average|Q" } });

    expect(await screen.findByRole("img", { name: "Synthetic chart of q-sa" })).toBeInTheDocument();

    fireEvent.click(screen.getByRole("radio", { name: "Original" }));
    fireEvent.change(select, { target: { value: "Unemployment rate|Rate|M" } });
    // Monthly has no original series, so the first monthly series is chosen.
    expect(
      await screen.findByRole("img", { name: "Synthetic chart of unemployment-rate-sa" }),
    ).toBeInTheDocument();
  });

  it("lets you pick a custom range", async () => {
    const fetchMock = mockFetch({
      [BASE]: observationsFor(saSeries, twoRows),
      [`${BASE}?start=2026-01-01&end=2026-01-01`]: observationsFor(saSeries, twoRows.slice(0, 1)),
    });
    renderWithClient(<SeriesExplorer series={[saSeries]} />);
    await screen.findByText("Data (2 periods)");

    fireEvent.click(screen.getByRole("button", { name: "Custom" }));
    const from = screen.getByLabelText("From");
    const to = screen.getByLabelText("To");
    expect(from).toHaveValue("2016-03");
    expect(to).toHaveValue("2026-02");
    fireEvent.change(from, { target: { value: "2026-01" } });
    fireEvent.change(to, { target: { value: "2026-01" } });

    expect(await screen.findByText("Data (1 period)")).toBeInTheDocument();
    expect(fetchMock).toHaveBeenCalledWith(
      new URL(`http://127.0.0.1:8000${BASE}?start=2026-01-01&end=2026-01-01`),
    );
  });

  it("says when a range has no observations", async () => {
    mockFetch({ [BASE]: observationsFor(saSeries, []) });
    renderWithClient(<SeriesExplorer series={[saSeries]} />);

    expect(await screen.findByText(/There are no observations in this range/)).toBeInTheDocument();
  });

  it("shows the API's message when the range is invalid", async () => {
    mockFetch({
      [BASE]: {
        status: 422,
        body: { detail: "The start date must be on or before the end date." },
      },
    });
    renderWithClient(<SeriesExplorer series={[saSeries]} />);

    expect(await screen.findByRole("alert")).toHaveTextContent(
      "The start date must be on or before the end date.",
    );
  });

  it("switches to a % change and labels it on the chart, table and CSV", async () => {
    const path = "/series/synthetic-index-q/observations";
    const change = { id: "pct_change_year", label: "% change on a year earlier" } as const;
    const fetchMock = mockFetch({
      [path]: observationsFor(indexSeries, twoRows),
      [`${path}?start=2016-05-01&transform=pct_change_year`]: observationsFor(
        indexSeries,
        [
          { ...twoRows[0]!, value: null, display_value: "" },
          { ...twoRows[1]!, value: "2.512345", display_value: "2.5" },
        ],
        change,
      ),
    });
    renderWithClient(<SeriesExplorer series={[indexSeries]} />);
    await screen.findByText("Data (2 periods)");
    expect(screen.getByRole("radio", { name: "Level" })).toBeChecked();

    fireEvent.click(screen.getByRole("radio", { name: "% change on a year earlier" }));

    expect(
      await screen.findByRole("img", {
        name: "Synthetic chart of synthetic-index-q (pct_change_year)",
      }),
    ).toBeInTheDocument();
    expect(
      screen.getByText("Showing: % change on a year earlier, %, synthetic"),
    ).toBeInTheDocument();
    expect(screen.getByText(/Calculated by EconBrief/)).toBeInTheDocument();
    const rows = within(screen.getByRole("table")).getAllByRole("row");
    expect(within(rows[1]!).getByText("2.5%")).toBeInTheDocument();
    expect(within(rows[2]!).getByText("No value")).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Download CSV" })).toHaveAttribute(
      "href",
      `http://127.0.0.1:8000${path}.csv?start=2016-05-01&transform=pct_change_year`,
    );
    expect(fetchMock).toHaveBeenLastCalledWith(
      new URL(`http://127.0.0.1:8000${path}?start=2016-05-01&transform=pct_change_year`),
    );
  });

  it("shows the level only for a series already in per cent, and says why", async () => {
    mockFetch({ [BASE]: observationsFor(saSeries, twoRows) });
    renderWithClient(<SeriesExplorer series={[saSeries]} />);
    await screen.findByText("Data (2 periods)");

    expect(screen.queryByRole("group", { name: "Show as" })).not.toBeInTheDocument();
    expect(
      screen.getByText(/already in per cent, so it is shown as published/),
    ).toBeInTheDocument();
  });

  it("falls back to the level when the next series has no % change", async () => {
    const indexPath = "/series/synthetic-index-q/observations";
    mockFetch({
      [indexPath]: observationsFor(indexSeries, twoRows),
      [`${indexPath}?start=2016-05-01&transform=pct_change_previous`]: observationsFor(
        indexSeries,
        twoRows,
        {
          id: "pct_change_previous",
          label: "% change on previous quarter",
        },
      ),
      [BASE]: observationsFor(saSeries, twoRows),
    });
    renderWithClient(<SeriesExplorer series={[indexSeries, saSeries]} />);
    await screen.findByText("Data (2 periods)");
    fireEvent.click(screen.getByRole("radio", { name: "% change on previous quarter" }));
    await screen.findByText(/Calculated by EconBrief/);

    fireEvent.change(screen.getByRole("combobox", { name: "Series" }), {
      target: { value: "Unemployment rate|Rate|M" },
    });

    expect(
      await screen.findByRole("img", { name: "Synthetic chart of unemployment-rate-sa" }),
    ).toBeInTheDocument();
    expect(screen.queryByText(/Calculated by EconBrief/)).not.toBeInTheDocument();
  });

  it("restores a view from the URL, and ignores values it does not know", async () => {
    window.history.replaceState(null, "", "/?series=unemployment-rate-trend&range=max&show=x");
    const path = "/series/unemployment-rate-trend/observations";
    const fetchMock = mockFetch({ [path]: observationsFor(trendSeries, twoRows) });
    renderWithClient(<SeriesExplorer series={[saSeries, trendSeries]} />);
    await screen.findByText("Data (2 periods)");

    expect(fetchMock).toHaveBeenCalledWith(new URL(`http://127.0.0.1:8000${path}`));
    expect(screen.getByRole("radio", { name: "Trend" })).toBeChecked();
    fireEvent.click(screen.getByRole("radio", { name: "Seasonally adjusted" }));
    fireEvent.click(screen.getByRole("button", { name: "10 years" }));
    expect(window.location.search).toBe("?show=x"); // defaults are left out
  });

  it("says when a custom month cannot be read", async () => {
    window.history.replaceState(null, "", "/?range=custom&from=March+2020&to=2026-02");
    mockFetch({ [BASE]: observationsFor(saSeries, twoRows) });
    renderWithClient(<SeriesExplorer series={[saSeries]} />);

    expect(screen.getByRole("alert")).toHaveTextContent("Enter each month as YYYY-MM");
    expect(screen.getByLabelText("From")).toHaveAttribute("aria-invalid", "true");
    expect(screen.getByLabelText("To")).toHaveAttribute("aria-invalid", "false");
    await screen.findByText("Data (2 periods)");
  });

  it("renders nothing without series", () => {
    mockFetch({});
    const { container } = renderWithClient(<SeriesExplorer series={[]} />);

    expect(container).toBeEmptyDOMElement();
  });
});
