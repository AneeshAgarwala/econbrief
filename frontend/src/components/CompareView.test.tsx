import { createEvent, fireEvent, screen, waitFor, within } from "@testing-library/react";

import type { SeriesOption } from "@/lib/api/client";
import { comparisonData, comparisonDetail, twoRows } from "@/test/data";
import { mockFetch, renderWithClient } from "@/test/render";

import { CompareView } from "./CompareView";
import { SERIES_MIME } from "./SeriesPicker";

vi.mock("./SeriesChart", () => ({
  SeriesChart: ({ spec }: { spec: { description: string } }) => (
    <div role="img" aria-label={spec.description} />
  ),
}));

afterEach(() => {
  vi.unstubAllGlobals();
});

function option(id: string, label: string, extra: Partial<SeriesOption> = {}): SeriesOption {
  return {
    id,
    name: label,
    label,
    indicator_id: id,
    indicator_name: label,
    theme_id: "labour",
    theme_name: "Labour",
    type: "rate",
    type_label: "Rates and ratios",
    unit: "%",
    frequency: "M",
    seasonal_adjustment: "Seasonally adjusted",
    subtitle: `${label} subtitle`,
    ...extra,
  };
}

const OPTIONS = [
  option("synthetic-index-q", "Series A"),
  option("unemployment-rate-sa", "Series B"),
  option("c", "Series C", { type: "index", type_label: "Indexes", frequency: "Q" }),
  option("d", "Series D", { seasonal_adjustment: "Trend", theme_id: "x", theme_name: "Other" }),
  option("e", "Series E"),
  option("f", "Series F"),
  option("g", "Series G"),
];

const [shared] = comparisonDetail.views;
const COMPARISON = {
  ...comparisonDetail,
  id: "custom",
  views: [shared],
  context_note: "Synthetic causal warning.",
};

function open(search = "", routes: Record<string, unknown> = {}) {
  window.history.replaceState(null, "", `/compare${search}`);
  const fetchMock = mockFetch({
    "/series": OPTIONS,
    "/compare": COMPARISON,
    "/compare/observations": comparisonData(shared!, twoRows),
    ...routes,
  });
  renderWithClient(<CompareView />);
  return fetchMock;
}

const addButton = (label: string) =>
  screen.getByRole("button", { name: `Add ${label} (${label} subtitle)` });

const picker = () => screen.getByRole("region", { name: "Series" });

function transfer(id: string, type = SERIES_MIME) {
  const data = new Map<string, string>([[type, id]]);
  return {
    types: [...data.keys()],
    getData: (t: string) => data.get(t) ?? "",
    setData: (t: string, v: string) => void data.set(t, v),
  };
}

describe("CompareView", () => {
  it("adds series by button, keeps them in the URL and shows the comparison", async () => {
    const fetchMock = open();
    await screen.findByText(/Drag a series here/);

    fireEvent.click(addButton("Series A"));
    expect(await screen.findByText(/Add at least one more series/)).toBeInTheDocument();
    fireEvent.click(addButton("Series B"));

    expect(
      await screen.findByRole("img", { name: "Synthetic comparison chart (published)" }),
    ).toBeInTheDocument();
    expect(window.location.search).toBe("?series=synthetic-index-q&series=unemployment-rate-sa");
    expect(screen.getByText("Synthetic causal warning.")).toBeInTheDocument();
    const query = "series=synthetic-index-q&series=unemployment-rate-sa";
    expect(fetchMock).toHaveBeenCalledWith(
      new URL(
        `http://127.0.0.1:8000/compare/observations?${query}&view=published&start=2021-01-01`,
      ),
    );
    expect(screen.getByRole("link", { name: "Download Excel" })).toHaveAttribute(
      "href",
      `http://127.0.0.1:8000/compare/export.xlsx?${query}&view=published&start=2021-01-01`,
    );
  });

  it("creates a brief of the series, view and range shown", async () => {
    const fetchMock = open("?series=synthetic-index-q&series=unemployment-rate-sa", {
      "POST /briefs/from-comparison": { status: 201, body: { id: "b1" } },
    });
    fireEvent.click(await screen.findByRole("button", { name: "Create brief" }));
    await waitFor(() => expect(window.location.pathname).toBe("/briefs/b1"));
    const init = fetchMock.mock.calls.find((c) => c[1]?.method === "POST")![1]!;
    expect(JSON.parse(init.body as string)).toEqual({
      comparison_id: null,
      series: ["synthetic-index-q", "unemployment-rate-sa"],
      view: "published",
      start: "2021-01-01",
      end: null,
    });
  });

  it("disables series that do not fit the first pick and says why", async () => {
    open("?series=synthetic-index-q");
    await screen.findByText(/Add at least one more series/);

    expect(addButton("Series A")).toHaveAccessibleDescription("Already selected");
    expect(addButton("Series C")).toHaveAccessibleDescription("Different type: Indexes");
    expect(addButton("Series D")).toHaveAccessibleDescription("Different adjustment: Trend");
    expect(addButton("Series C")).toHaveAttribute("aria-disabled", "true");
    expect(addButton("Series B")).toHaveAttribute("aria-disabled", "false");

    fireEvent.click(addButton("Series C"));
    expect(window.location.search).toBe("?series=synthetic-index-q");
  });

  it("has no limit on the number of series", async () => {
    open("?series=synthetic-index-q&series=unemployment-rate-sa&series=e&series=f");
    await screen.findByText("Selected (4)");
    fireEvent.click(addButton("Series G"));
    expect(await screen.findByText("Selected (5)")).toBeInTheDocument();
  });

  it("adds a dragged series, but not one that does not fit or other content", async () => {
    open("?series=synthetic-index-q");
    const area = (await screen.findByText(/Add at least one more/)).closest("section")!;
    const dataTransfer = transfer("");
    fireEvent.dragStart(addButton("Series E").closest("li")!, { dataTransfer });
    const over = createEvent.dragOver(area, { dataTransfer });
    fireEvent(area, over);
    expect(over.defaultPrevented).toBe(true);
    fireEvent.dragLeave(area);
    fireEvent.drop(area, { dataTransfer });
    expect(window.location.search).toBe("?series=synthetic-index-q&series=e");

    fireEvent.drop(area, { dataTransfer: transfer("c") });
    const text = transfer("f", "text/plain");
    const foreign = createEvent.dragOver(area, { dataTransfer: text });
    fireEvent(area, foreign);
    expect(foreign.defaultPrevented).toBe(false);
    fireEvent.drop(area, { dataTransfer: text });
    expect(window.location.search).toBe("?series=synthetic-index-q&series=e");
  });

  it("removes and clears series, keeping focus in the selection", async () => {
    open("?series=synthetic-index-q&series=e");
    fireEvent.click(await screen.findByRole("button", { name: "Remove Series A" }));
    expect(window.location.search).toBe("?series=e");
    expect(screen.getByRole("heading", { name: /Selected/ })).toHaveFocus();

    fireEvent.click(screen.getByRole("button", { name: "Clear all" }));
    expect(window.location.search).toBe("");
    expect(screen.getByText(/Drag a series here/)).toBeInTheDocument();
  });

  it("keeps the view and range when the selection changes, until it is cleared", async () => {
    open("?series=synthetic-index-q&series=unemployment-rate-sa&series=e&range=5y");
    fireEvent.click(await screen.findByRole("button", { name: "Remove Series E" }));
    expect(window.location.search).toBe(
      "?series=synthetic-index-q&series=unemployment-rate-sa&range=5y",
    );
    expect(await screen.findByRole("button", { name: "5 years" })).toHaveAttribute(
      "aria-pressed",
      "true",
    );
    fireEvent.click(screen.getByRole("button", { name: "Clear all" }));
    expect(window.location.search).toBe("");
  });

  it("filters by type, frequency, adjustment and theme", async () => {
    open();
    expect(await screen.findByText("7 of 7 series")).toBeInTheDocument();

    for (const [name, value, left] of [
      ["Type", "index", "Series C"],
      ["Frequency", "Q", "Series C"],
      ["Adjustment", "Trend", "Series D"],
      ["Theme", "x", "Series D"],
    ] as const) {
      fireEvent.change(screen.getByLabelText(name), { target: { value } });
      expect(screen.getByText("1 of 7 series")).toBeInTheDocument();
      expect(within(picker()).getByRole("listitem")).toHaveTextContent(left);
      fireEvent.change(screen.getByLabelText(name), { target: { value: "" } });
    }
  });

  it("shows the API's reason for a bookmarked selection that cannot be compared", async () => {
    open("?series=synthetic-index-q&series=gone", {
      "/compare": { status: 404, body: { detail: "No series with ID 'gone'" } },
    });
    expect(await screen.findByRole("alert")).toHaveTextContent("No series with ID 'gone'");
    expect(screen.getByRole("button", { name: "Remove gone" })).toBeInTheDocument();
  });

  it("shows an error when the series cannot be loaded", async () => {
    open("", { "/series": { status: 500, body: { detail: "Synthetic failure" } } });
    expect(await screen.findByRole("alert")).toHaveTextContent("Synthetic failure");
  });
});
