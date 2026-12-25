import { fireEvent, render, screen } from "@testing-library/react";

import { Citation } from "./Citation";

afterEach(() => vi.unstubAllGlobals());

describe("Citation", () => {
  it("copies the reference", async () => {
    const writeText = vi.fn(() => Promise.resolve());
    vi.stubGlobal("navigator", { clipboard: { writeText } });
    render(<Citation text="Synthetic reference." />);

    fireEvent.click(screen.getByText("Copy citation"));

    expect(await screen.findByText("Copied")).toBeInTheDocument();
    expect(writeText).toHaveBeenCalledWith("Synthetic reference.");
  });

  it("says when copying is not possible", async () => {
    vi.stubGlobal("navigator", {});
    render(<Citation text="Synthetic reference." />);

    fireEvent.click(screen.getByText("Copy citation"));

    expect(await screen.findByText(/Could not copy/)).toBeInTheDocument();
  });
});
