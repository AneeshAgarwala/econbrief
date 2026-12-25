import { screen, within } from "@testing-library/react";

import { comparisonData, comparisonDetail, twoRows } from "@/test/data";
import { mockFetch, renderWithClient } from "@/test/render";

import { ComparisonPageView } from "./ComparisonPageView";

vi.mock("./SeriesChart", () => ({ SeriesChart: () => <div data-testid="chart" /> }));

afterEach(() => vi.unstubAllGlobals());

describe("ComparisonPageView", () => {
  it("shows the context note, its references and the draft notice", async () => {
    mockFetch({
      "/comparisons/synthetic-comparison": comparisonDetail,
      "/comparisons/synthetic-comparison/observations": comparisonData(
        comparisonDetail.views[0]!,
        twoRows,
      ),
    });
    renderWithClient(<ComparisonPageView comparisonId="synthetic-comparison" />);

    const why = await screen.findByRole("region", { name: "Why these are compared" });
    expect(within(why).getByText("Synthetic context note.")).toBeInTheDocument();
    expect(within(why).getByText(/^Draft\./)).toBeInTheDocument();
    const notes = screen.getByRole("region", { name: "Official notes" });
    expect(within(notes).getByRole("link", { name: "Synthetic explainer" })).toHaveAttribute(
      "href",
      "https://example.test/explainer",
    );
  });
});
