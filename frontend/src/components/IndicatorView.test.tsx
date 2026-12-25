import { screen, within } from "@testing-library/react";

import { alsoLatest, saSeries, unemploymentDetail } from "@/test/data";
import { mockFetch, renderWithClient } from "@/test/render";

import { IndicatorView } from "./IndicatorView";

vi.mock("./SeriesChart", () => ({ SeriesChart: () => <div data-testid="chart" /> }));

afterEach(() => vi.unstubAllGlobals());

describe("IndicatorView", () => {
  it("links to the predefined comparisons that include the indicator", async () => {
    mockFetch({
      "/indicators/unemployment-rate": unemploymentDetail,
      "/comparisons?indicator=unemployment-rate": [
        {
          id: "unemployment-vs-wages",
          name: "Unemployment rate vs Wage Price Index growth",
          labels: ["Unemployment rate", "WPI, annual % change"],
        },
      ],
    });
    renderWithClient(<IndicatorView indicatorId="unemployment-rate" />);

    const section = await screen.findByRole("region", { name: "Compare with other indicators" });
    expect(
      within(section).getByRole("link", { name: "Unemployment rate vs Wage Price Index growth" }),
    ).toHaveAttribute("href", "/comparisons/unemployment-vs-wages");
    expect(within(section).getByText(/Unemployment rate, WPI, annual % change/)).toBeVisible();
  });

  it("has no comparisons section when none include the indicator", async () => {
    mockFetch({
      "/indicators/unemployment-rate": unemploymentDetail,
      "/comparisons?indicator=unemployment-rate": [],
    });
    renderWithClient(<IndicatorView indicatorId="unemployment-rate" />);
    await screen.findByRole("heading", { level: 1 });

    expect(
      screen.queryByRole("region", { name: "Compare with other indicators" }),
    ).not.toBeInTheDocument();
  });

  it("shows metadata, latest value, update date and source links", async () => {
    mockFetch({ "/indicators/unemployment-rate": unemploymentDetail });
    renderWithClient(<IndicatorView indicatorId="unemployment-rate" />);

    expect(await screen.findByRole("heading", { level: 1 })).toHaveTextContent("Unemployment rate");
    expect(
      screen.getByText("Unemployed people as a share of the labour force."),
    ).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Employment and the labour market" })).toHaveAttribute(
      "href",
      "/themes/labour",
    );

    const latest = screen.getByRole("region", { name: "Latest value" });
    expect(within(latest).getByText("4.3%")).toBeInTheDocument();
    expect(
      within(latest).getByText("February 2026 · Rate, %, seasonally adjusted, monthly"),
    ).toBeInTheDocument();
    expect(within(latest).getByText("Australian Bureau of Statistics")).toBeInTheDocument();
    expect(within(latest).getByText("21 Dec 2026")).toBeInTheDocument();
    expect(within(latest).queryByRole("note")).not.toBeInTheDocument();
    expect(
      within(latest).getByText("Retrieved 18 Dec 2026, published 17 Dec 2026"),
    ).toBeInTheDocument();
    expect(
      within(latest).getByText(
        "Source: ABS, Unemployment rate (series SYNTHETIC.KEY.SA), retrieved 18 Dec 2026.",
      ),
    ).toBeInTheDocument();

    const series = screen.getByRole("region", { name: "Available series" });
    const links = within(series).getAllByRole("link", { name: "ABS LF" });
    expect(links.map((a) => a.getAttribute("href"))).toEqual([
      "https://example.test/sa.csv",
      "https://example.test/trend.csv",
    ]);
    expect(within(series).getByText("No data yet")).toBeInTheDocument();
  });

  it("shows guidance, known breaks and official notes, marked as a draft", async () => {
    mockFetch({ "/indicators/unemployment-rate": unemploymentDetail });
    renderWithClient(<IndicatorView indicatorId="unemployment-rate" />);

    const about = await screen.findByRole("region", { name: "About this indicator" });
    for (const text of ["Synthetic context.", "Synthetic definition.", "Synthetic timing."]) {
      expect(within(about).getByText(text)).toBeInTheDocument();
    }
    expect(within(about).getByText("Seasonally adjusted, Trend")).toBeInTheDocument();
    expect(within(about).getByText("monthly")).toBeInTheDocument();
    expect(within(about).getByText("April 2020: Synthetic break.")).toBeInTheDocument();
    expect(
      within(about).getByText("Affects: Unemployment rate (Rate, %, trend, monthly)"),
    ).toBeInTheDocument();
    expect(within(about).getByRole("link", { name: "Synthetic methodology" })).toHaveAttribute(
      "href",
      "https://example.test/method",
    );
    expect(
      within(about).getByRole("link", { name: "Archived copy of Synthetic methodology" }),
    ).toHaveAttribute("href", "https://example.test/archive");
    expect(within(about).getByText(/^Draft\./)).toBeInTheDocument();
  });

  it("drops the draft notice once reviewed, and says when no breaks are recorded", async () => {
    mockFetch({
      "/indicators/unemployment-rate": {
        ...unemploymentDetail,
        guidance: {
          ...unemploymentDetail.guidance,
          awaiting_review: false,
          breaks: [],
          data_origin: "Synthetic origin.",
        },
      },
    });
    renderWithClient(<IndicatorView indicatorId="unemployment-rate" />);

    const about = await screen.findByRole("region", { name: "About this indicator" });
    expect(within(about).queryByText(/^Draft\./)).not.toBeInTheDocument();
    expect(within(about).getByText(/has not recorded any/)).toBeInTheDocument();
    expect(within(about).getByText("Synthetic origin.")).toBeInTheDocument();
  });

  it("shows newer and calculated values, and warns when an update is due", async () => {
    mockFetch({
      "/indicators/unemployment-rate": {
        ...unemploymentDetail,
        also_latest: alsoLatest,
        series: [{ ...saSeries, update_due: true }],
      },
    });
    renderWithClient(<IndicatorView indicatorId="unemployment-rate" />);

    const latest = await screen.findByRole("region", { name: "Latest value" });
    expect(within(latest).getByText("4.4% monthly, March 2026")).toBeInTheDocument();
    const calculated = within(latest).getByText("1.9% on a year earlier").closest("p");
    expect(calculated).toHaveTextContent("(calculated by EconBrief)");
    expect(within(latest).getByRole("note")).toHaveTextContent("A newer release has probably");
  });

  it("explains when the default series has no data yet", async () => {
    mockFetch({
      "/indicators/new": {
        ...unemploymentDetail,
        id: "new",
        series: [
          {
            ...saSeries,
            latest: null,
            last_retrieved_at: null,
            source_published: null,
            source_line: "Source: ABS, Unemployment rate (series SYNTHETIC.KEY.SA).",
          },
        ],
      },
    });
    renderWithClient(<IndicatorView indicatorId="new" />);

    const latest = await screen.findByRole("region", { name: "Latest value" });
    expect(
      within(latest).getByText("No observations have been retrieved for this series yet."),
    ).toBeInTheDocument();
    expect(within(latest).getByText("Not yet retrieved")).toBeInTheDocument();
    expect(
      within(latest).getByText("Source: ABS, Unemployment rate (series SYNTHETIC.KEY.SA)."),
    ).toBeInTheDocument();
  });

  it("shows the API's message for an unknown indicator", async () => {
    mockFetch({
      "/indicators/nope": { status: 404, body: { detail: "No indicator with ID 'nope'" } },
    });
    renderWithClient(<IndicatorView indicatorId="nope" />);

    expect(await screen.findByRole("alert")).toHaveTextContent("No indicator with ID 'nope'");
  });
});
