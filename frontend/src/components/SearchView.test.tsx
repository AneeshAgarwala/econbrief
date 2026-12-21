import { screen } from "@testing-library/react";

import { unemployment } from "@/test/data";
import { mockFetch, renderWithClient } from "@/test/render";

import { SearchView } from "./SearchView";

afterEach(() => vi.unstubAllGlobals());

describe("SearchView", () => {
  it("shows matching indicators with their theme", async () => {
    mockFetch({ "/indicators/search?q=jobs": { query: "jobs", results: [unemployment] } });
    renderWithClient(<SearchView query="jobs" />);

    expect(await screen.findByText("1 indicator matches “jobs”")).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Unemployment rate" })).toHaveAttribute(
      "href",
      "/indicators/unemployment-rate",
    );
    expect(screen.getByText("Employment and the labour market")).toBeInTheDocument();
  });

  it("counts several results", async () => {
    mockFetch({
      "/indicators/search?q=rate": {
        query: "rate",
        results: [unemployment, { ...unemployment, id: "x", name: "Another rate" }],
      },
    });
    renderWithClient(<SearchView query="rate" />);

    expect(await screen.findByText("2 indicators match “rate”")).toBeInTheDocument();
  });

  it("says so when nothing matches", async () => {
    mockFetch({ "/indicators/search?q=zzz": { query: "zzz", results: [] } });
    renderWithClient(<SearchView query="zzz" />);

    expect(await screen.findByText(/No indicators match “zzz”/)).toBeInTheDocument();
  });

  it("asks for a word when the query is blank, without calling the API", () => {
    const fetchMock = mockFetch({});
    renderWithClient(<SearchView query="  " />);

    expect(screen.getByText("Enter a word to search for.")).toBeInTheDocument();
    expect(fetchMock).not.toHaveBeenCalled();
  });

  it("shows an error when the search fails", async () => {
    mockFetch({ "/indicators/search?q=cpi": { status: 500, body: {} } });
    renderWithClient(<SearchView query="cpi" />);

    expect(await screen.findByRole("alert")).toHaveTextContent("HTTP 500");
  });
});
