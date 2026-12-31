import { render, screen } from "@testing-library/react";

import { SiteHeader } from "./SiteHeader";

vi.mock("next/form", () => ({
  default: (props: React.ComponentProps<"form">) => <form {...props} />,
}));

const visit = (path: string) => {
  window.history.replaceState(null, "", path);
  render(<SiteHeader />);
};

describe("SiteHeader", () => {
  it("marks the current page, and does not confuse /compare with /comparisons", () => {
    visit("/comparisons");
    expect(screen.getByRole("link", { name: "Comparisons" })).toHaveAttribute(
      "aria-current",
      "page",
    );
    expect(screen.getByRole("link", { name: "Compare" })).not.toHaveAttribute("aria-current");
  });

  it("marks the section of a page within it", () => {
    visit("/briefs/1");
    expect(screen.getByRole("link", { name: "Briefs" })).toHaveAttribute("aria-current", "true");
  });

  it("offers search, except on pages with their own search box", () => {
    visit("/briefs");
    expect(screen.getByRole("searchbox", { name: "Search indicators" })).toBeInTheDocument();
  });

  it.each(["/", "/search"])("leaves search to the page at %s", (path) => {
    visit(path);
    expect(screen.queryByRole("searchbox")).not.toBeInTheDocument();
  });
});
