import { screen, within } from "@testing-library/react";

import { alsoLatest, employment, unemployment } from "@/test/data";
import { mockFetch, renderWithClient } from "@/test/render";

import Home from "./page";

vi.mock("next/form", () => ({
  default: (props: React.ComponentProps<"form">) => <form {...props} />,
}));

afterEach(() => vi.unstubAllGlobals());

describe("Home page", () => {
  it("shows the headline, search and themes", async () => {
    mockFetch({
      "/themes": [{ id: "rates", name: "Interest rates and monetary policy", indicator_count: 6 }],
      "/indicators/key": [{ ...unemployment, also_latest: alsoLatest }, employment],
      "/comparisons": [{ id: "a-vs-b", name: "A vs B", labels: ["A", "B"] }],
    });
    renderWithClient(<Home />);

    expect(
      screen.getByRole("heading", { level: 1, name: /From economic data/ }),
    ).toBeInTheDocument();
    expect(screen.getByRole("searchbox", { name: "Search indicators" })).toHaveAttribute(
      "name",
      "q",
    );
    expect(
      await screen.findByRole("link", { name: /Interest rates and monetary policy/ }),
    ).toBeInTheDocument();
    const figures = await screen.findByRole("region", { name: "Latest figures" });
    expect(within(figures).getByText("4.3%")).toBeInTheDocument();
    expect(within(figures).getByText("4.4% monthly, March 2026")).toBeInTheDocument();
    expect(within(figures).getByText("No data yet")).toBeInTheDocument();
    expect(await screen.findByRole("link", { name: "A vs B" })).toBeInTheDocument();
  });
});
