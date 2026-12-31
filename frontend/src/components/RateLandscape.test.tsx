import { screen } from "@testing-library/react";

import { unemployment } from "@/test/data";
import { mockFetch, renderWithClient } from "@/test/render";

import { RateLandscape } from "./RateLandscape";

afterEach(() => vi.unstubAllGlobals());

// Synthetic values.
const row = (year: number, value: string | null) => ({
  period_start: `${year}-01-01`,
  period_label: `January ${year}`,
  value,
  display_value: value,
  release_tag: "synthetic",
  compared_release_tag: null,
});

const key = [
  { ...unemployment, id: "cash-rate-target", latest: { ...unemployment.latest, series_id: "s1" } },
];

const observations = (rows: ReturnType<typeof row>[]) => ({
  series: { name: "Cash rate target", subtitle: "Monthly", source_line: "Source: synthetic." },
  unit: "%",
  observations: rows,
});

describe("RateLandscape", () => {
  it("draws the series with its first and latest values, source and link", async () => {
    mockFetch({
      "/indicators/key": key,
      "/series/s1/observations": observations([
        row(1999, "8"),
        row(2000, "6"),
        row(2001, null),
        row(2002, "4"),
        row(2003, "2"),
      ]),
    });
    const { container } = renderWithClient(<RateLandscape />);

    expect(
      await screen.findByRole("img", {
        name: "Cash rate target, Monthly, from January 1999 to January 2003",
      }),
    ).toBeInTheDocument();
    expect(screen.getByText("8%")).toBeInTheDocument();
    expect(screen.getByText("2%")).toBeInTheDocument();
    expect(screen.getByText("2000")).toBeInTheDocument();
    expect(screen.getByText("Source: synthetic.")).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Cash rate target" })).toHaveAttribute(
      "href",
      "/indicators/cash-rate-target",
    );
    // The missing period splits the line in two.
    expect(container.querySelectorAll("svg g")).toHaveLength(2);
  });

  it.each([
    ["there is no such indicator", { "/indicators/key": [unemployment] }],
    ["the series fails to load", { "/indicators/key": key }],
    [
      "there are too few values",
      { "/indicators/key": key, "/series/s1/observations": observations([row(2000, "6")]) },
    ],
  ])("shows nothing when %s", async (_, routes) => {
    mockFetch(routes);
    const { container } = renderWithClient(<RateLandscape />);
    await vi.waitFor(() => expect(container).toBeEmptyDOMElement());
  });
});
