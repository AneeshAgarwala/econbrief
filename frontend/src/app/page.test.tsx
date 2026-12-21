import { screen } from "@testing-library/react";

import { mockFetch, renderWithClient } from "@/test/render";

import Home from "./page";

vi.mock("next/form", () => ({
  default: (props: React.ComponentProps<"form">) => <form {...props} />,
}));

afterEach(() => vi.unstubAllGlobals());

describe("Home page", () => {
  it("shows the product name, search and themes", async () => {
    mockFetch({
      "/themes": [{ id: "rates", name: "Interest rates and monetary policy", indicator_count: 6 }],
    });
    renderWithClient(<Home />);

    expect(screen.getByRole("heading", { level: 1, name: "EconBrief" })).toBeInTheDocument();
    expect(screen.getByRole("searchbox", { name: "Search indicators" })).toHaveAttribute(
      "name",
      "q",
    );
    expect(
      await screen.findByRole("link", { name: /Interest rates and monetary policy/ }),
    ).toBeInTheDocument();
  });
});
