import { render, screen } from "@testing-library/react";

import { SeriesChart } from "./SeriesChart";

const embed = vi.fn();
vi.mock("react-vega", () => ({
  VegaEmbed: (props: Record<string, unknown>) => {
    embed(props);
    return <div role={props.role as string} aria-label={props["aria-label"] as string} />;
  },
}));

describe("SeriesChart", () => {
  it("renders the API's spec as an image labelled with its description", () => {
    const spec = { description: "Line chart of something", mark: "line" };
    render(<SeriesChart spec={spec} />);

    expect(screen.getByRole("img", { name: "Line chart of something" })).toBeInTheDocument();
    expect(embed).toHaveBeenCalledWith(
      expect.objectContaining({ spec, options: { actions: false, renderer: "svg" } }),
    );
  });

  const comparison = {
    description: "Two lines",
    title: { text: "A vs B", subtitle: ["A: index", "B: index"] },
    usermeta: {
      legend: [
        { label: "Series A", colour: "#000", dash: [] },
        { label: "Series B", colour: "#555", dash: [6, 3] },
      ],
    },
    layer: [
      { mark: { type: "line" } },
      { name: "label-0", mark: { type: "text", text: "Series A" } },
      { name: "source", mark: { type: "text", text: ["Source: synthetic."] } },
    ],
  };
  const embedded = () => (embed.mock.lastCall![0] as { spec: { layer: unknown[] } }).spec;

  it("shows the title and source as text outside the chart", () => {
    render(<SeriesChart spec={comparison} />);

    for (const text of ["A vs B", "A: index", "B: index", "Source: synthetic."]) {
      expect(screen.getByText(text)).toBeInTheDocument();
    }
    expect(embedded()).not.toHaveProperty("title");
    expect(embedded().layer).toEqual(comparison.layer.slice(0, 2));
    expect(screen.queryByRole("list")).not.toBeInTheDocument();
  });

  it("uses a legend instead of direct labels on a narrow screen", () => {
    vi.spyOn(window, "matchMedia").mockReturnValue({
      matches: true,
      addEventListener: () => {},
      removeEventListener: () => {},
    } as never);
    render(<SeriesChart spec={comparison} />);

    expect(embedded().layer).toEqual(comparison.layer.slice(0, 1));
    expect(screen.getAllByRole("listitem").map((li) => li.textContent)).toEqual([
      "Series A",
      "Series B",
    ]);
    vi.restoreAllMocks();
  });

  it("falls back to a generic label", () => {
    render(<SeriesChart spec={{ mark: "line" }} />);

    expect(screen.getByRole("img", { name: "Chart" })).toBeInTheDocument();
  });
});
