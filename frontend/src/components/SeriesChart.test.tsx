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

  it("falls back to a generic label", () => {
    render(<SeriesChart spec={{ mark: "line" }} />);

    expect(screen.getByRole("img", { name: "Chart" })).toBeInTheDocument();
  });
});
