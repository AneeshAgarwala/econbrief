import { render, screen } from "@testing-library/react";

import { ErrorMessage } from "./QueryStatus";

describe("ErrorMessage", () => {
  it("uses a generic message for unexpected errors", () => {
    render(<ErrorMessage error={new Error("boom")} />);

    expect(screen.getByRole("alert")).toHaveTextContent(
      "Something went wrong while loading this page. Try again.",
    );
  });
});
