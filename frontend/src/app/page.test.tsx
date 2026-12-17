import { render, screen } from "@testing-library/react";

import Home from "./page";

describe("Home page", () => {
  it("shows the product name and theme", () => {
    render(<Home />);

    expect(screen.getByRole("heading", { level: 1, name: "EconBrief" })).toBeInTheDocument();
    expect(screen.getByText("From economic data to research insight.")).toBeInTheDocument();
  });
});
