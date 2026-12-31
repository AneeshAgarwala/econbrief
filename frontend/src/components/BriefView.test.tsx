import { fireEvent, screen, waitFor, within } from "@testing-library/react";

import type { BriefDetail } from "@/lib/api/client";
import { observationsFor, saSeries, twoRows } from "@/test/data";
import { mockFetch, renderWithClient } from "@/test/render";

import { BriefList } from "./BriefList";
import { BriefView } from "./BriefView";
import { SeriesExplorer } from "./SeriesExplorer";

vi.mock("./SeriesChart", () => ({ SeriesChart: () => <div data-testid="chart" /> }));

afterEach(() => {
  vi.unstubAllGlobals();
  vi.restoreAllMocks();
});

function section(
  id: BriefDetail["sections"][number]["id"],
  title: string,
  generated: string | null,
): BriefDetail["sections"][number] {
  return {
    id,
    title,
    text: generated ?? "",
    generated_text: generated,
    edited: false,
    ai_draft: null,
  };
}

const brief: BriefDetail = {
  id: "b1",
  title: "Synthetic brief",
  indicator_id: "unemployment-rate",
  indicator_name: "Unemployment rate",
  created_at: "2026-12-25T00:00:00Z",
  updated_at: "2026-12-26T00:00:00Z",
  sections: [
    section("latest", "Latest observation", "Synthetic fact."),
    section("trend", "Historical trend", "Synthetic trend."),
    section("suggests", "What it may suggest", null),
  ],
  series: [
    {
      series_id: "unemployment-rate-sa",
      transform: "level",
      label: "Unemployment rate",
      subtitle: "Rate, %",
      indicator_id: "unemployment-rate",
      retrieved_at: "2026-12-17T00:00:00Z",
    },
  ],
  layout: [
    { item: "chart-0", kind: "chart", index: 0, section: "trend", paragraph: null },
    { item: "table-M", kind: "table", index: 0, section: "trend", paragraph: null },
  ],
  layout_changed: false,
  charts: [{}],
  tables: [
    {
      frequency: "M",
      columns: [{ label: "Unemployment rate", unit: "%", subtitle: "Rate, %" }],
      rows: [
        { period_start: "2026-03-01", period_label: "March 2026", values: [null] },
        { period_start: "2026-02-01", period_label: "February 2026", values: ["4.3"] },
      ],
      total_periods: 3,
    },
  ],
  guidance_awaiting_review: true,
  data_changed: false,
};

const button = (name: string) => screen.getByRole("button", { name });

describe("BriefView", () => {
  it("shows the sections, chart and table, with a Markdown download", async () => {
    mockFetch({ "/briefs/b1": brief });
    renderWithClient(<BriefView briefId="b1" />);

    expect(await screen.findByRole("heading", { level: 1 })).toHaveTextContent("Synthetic brief");
    expect(document.title).toBe("Synthetic brief | EconBrief");
    const trend = screen.getByRole("region", { name: "2. Historical trend" });
    expect(within(trend).getByTestId("chart")).toBeInTheDocument();
    expect(within(trend).getByText(/latest 2 of 3 periods/)).toBeInTheDocument();
    expect(within(trend).getByText("4.3")).toBeInTheDocument();
    expect(within(trend).getByText("No value")).toBeInTheDocument();
    expect(screen.getByText(/^Draft guidance/)).toBeInTheDocument();
    expect(screen.queryByRole("note")).not.toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Download Markdown" })).toHaveAttribute(
      "href",
      "http://127.0.0.1:8000/briefs/b1/export.zip",
    );
    expect(button("Save")).toBeDisabled();
  });

  it("saves only what changed, and keeps the export in step with what is saved", async () => {
    const saved = {
      ...brief,
      title: "New title",
      sections: brief.sections.map((s) => (s.id === "suggests" ? { ...s, text: "My view." } : s)),
    };
    const fetchMock = mockFetch({ "/briefs/b1": brief, "PATCH /briefs/b1": saved });
    renderWithClient(<BriefView briefId="b1" />);

    fireEvent.change(await screen.findByLabelText("Title"), { target: { value: "New title" } });
    fireEvent.change(screen.getByRole("textbox", { name: /What it may suggest/ }), {
      target: { value: "My view." },
    });
    expect(screen.getByRole("status")).toHaveTextContent("Unsaved changes");
    expect(screen.queryByRole("link", { name: "Download Markdown" })).not.toBeInTheDocument();
    const leaving = new Event("beforeunload", { cancelable: true });
    window.dispatchEvent(leaving);
    expect(leaving.defaultPrevented).toBe(true);
    fireEvent.click(button("Save"));

    await waitFor(() => expect(screen.getByRole("status")).toHaveTextContent("All changes saved"));
    const init = fetchMock.mock.lastCall![1]!;
    expect(init.method).toBe("PATCH");
    expect(JSON.parse(init.body as string)).toEqual({
      title: "New title",
      sections: { suggests: "My view." },
    });
    expect(screen.getByRole("link", { name: "Download Markdown" })).toBeInTheDocument();
  });

  it("flags edited text that EconBrief generated, and can restore it", async () => {
    mockFetch({ "/briefs/b1": brief });
    renderWithClient(<BriefView briefId="b1" />);
    await screen.findByText("Synthetic fact.");
    expect(screen.getAllByRole("textbox")).toHaveLength(2); // the title and the user's section

    fireEvent.click(button("Edit Latest observation"));
    fireEvent.change(screen.getByRole("textbox", { name: "1. Latest observation" }), {
      target: { value: "Something else." },
    });
    expect(screen.getByText(/^Edited by the author/)).toBeInTheDocument();
    fireEvent.click(button("Finish editing Latest observation"));
    expect(screen.getByTestId("text-latest")).toHaveTextContent("Something else.");

    fireEvent.click(button("Restore the original text of Latest observation"));
    expect(screen.queryByText(/^Edited by the author/)).not.toBeInTheDocument();
    expect(screen.getByRole("status")).toHaveTextContent("All changes saved");
  });

  it("keeps the text on screen when saving fails, and says when figures have changed", async () => {
    mockFetch({
      "/briefs/b1": { ...brief, data_changed: true },
      "PATCH /briefs/b1": { status: 500, body: { detail: "Database is locked" } },
    });
    const print = vi.fn();
    vi.stubGlobal("print", print);
    renderWithClient(<BriefView briefId="b1" />);
    expect(await screen.findByRole("note")).toHaveTextContent("Newer or revised figures");

    const box = screen.getByRole("textbox", { name: /What it may suggest/ });
    fireEvent.change(box, { target: { value: "Keep me." } });
    fireEvent.click(button("Save"));
    expect(await screen.findByRole("alert")).toHaveTextContent("Database is locked");
    expect(box).toHaveValue("Keep me.");
    fireEvent.click(button("Print or save as PDF"));
    expect(print).toHaveBeenCalledOnce();
  });

  describe("changing its series", () => {
    const second = {
      ...brief.series[0]!,
      series_id: "synthetic-index-q",
      label: "Synthetic index",
    };
    const two: BriefDetail = {
      ...brief,
      title: "Two series",
      series: [...brief.series, second],
      charts: [{}, {}],
      layout: [
        ...brief.layout,
        { item: "chart-1", kind: "chart", index: 1, section: "trend", paragraph: null },
      ],
      sections: brief.sections.map((s) =>
        s.generated_text === null
          ? s
          : { ...s, text: `${s.text} Both.`, generated_text: `${s.text} Both.` },
      ),
    };
    const option = (id: string, label: string, unit: string) => ({
      ...second,
      id,
      name: label,
      label,
      subtitle: "Synthetic",
      indicator_name: label,
      theme_id: "t",
      theme_name: "T",
      type: "index",
      type_label: "Indexes",
      unit,
      frequency: "Q",
      seasonal_adjustment: "Original",
    });
    const options = [
      option("unemployment-rate-sa", "Unemployment rate", "%"),
      option("synthetic-index-q", "Synthetic index", "index"),
    ];
    const add = (label: string) => screen.getByRole("button", { name: `Add ${label} (Synthetic)` });

    it("adds one, takes the new text and keeps unsaved work", async () => {
      const fetchMock = mockFetch({
        "/briefs/b1": brief,
        "/series": options,
        "POST /briefs/b1/series": two,
      });
      renderWithClient(<BriefView briefId="b1" />);
      fireEvent.change(await screen.findByRole("textbox", { name: /What it may suggest/ }), {
        target: { value: "My view." },
      });
      expect(screen.queryByRole("button", { name: /^Remove/ })).not.toBeInTheDocument();
      fireEvent.click(button("Add series"));
      await screen.findByText("2 of 2 series");
      expect(add("Unemployment rate")).toHaveAccessibleDescription("Already in this brief");

      fireEvent.change(screen.getByLabelText("Show as"), { target: { value: "pct_change_year" } });
      expect(add("Unemployment rate")).toHaveAccessibleDescription(/^Already in per cent/);
      fireEvent.click(add("Synthetic index"));

      expect(await screen.findByText("Added Synthetic index.")).toBeInTheDocument();
      expect(JSON.parse(fetchMock.mock.lastCall![1]!.body as string)).toEqual({
        series_id: "synthetic-index-q",
        transform: "pct_change_year",
      });
      expect(screen.getByLabelText("Title")).toHaveValue("Two series");
      expect(screen.getByTestId("text-latest")).toHaveTextContent("Synthetic fact. Both.");
      expect(screen.getByRole("textbox", { name: /What it may suggest/ })).toHaveValue("My view.");
      expect(screen.getAllByTestId("chart")).toHaveLength(2);
      expect(button("Remove Unemployment rate")).toBeInTheDocument();
    });

    it("removes one, and says that edited sections keep their text", async () => {
      mockFetch({
        "/briefs/b1": two,
        "DELETE /briefs/b1/series/synthetic-index-q?transform=level": brief,
      });
      renderWithClient(<BriefView briefId="b1" />);
      fireEvent.click(await screen.findByRole("button", { name: "Edit Latest observation" }));
      fireEvent.change(screen.getByRole("textbox", { name: "1. Latest observation" }), {
        target: { value: "Mine." },
      });
      fireEvent.click(button("Remove Synthetic index"));
      expect(await screen.findByText(/^Removed Synthetic index/)).toHaveTextContent(
        "Sections you have edited keep your text",
      );
      expect(screen.getByTestId("text-latest")).toHaveTextContent("Mine.");
      fireEvent.click(button("Restore the original text of Latest observation"));
      expect(screen.getByTestId("text-latest")).toHaveTextContent(/^Synthetic fact\.$/);
    });

    it("says why a series could not be added", async () => {
      mockFetch({
        "/briefs/b1": { ...two, data_changed: true },
        "/series": options,
        "POST /briefs/b1/series": { status: 422, body: { detail: "No observations of it." } },
      });
      renderWithClient(<BriefView briefId="b1" />);
      expect(await screen.findByRole("note")).toHaveTextContent("remove a series and add it again");
      fireEvent.click(button("Add series"));
      await screen.findByText("2 of 2 series");
      fireEvent.change(screen.getByLabelText("Show as"), { target: { value: "pct_change_year" } });
      fireEvent.click(add("Synthetic index"));
      expect(await screen.findByRole("alert")).toHaveTextContent("No observations of it.");
    });
  });

  describe("moving charts and tables", () => {
    const moved: BriefDetail = {
      ...brief,
      layout: [{ ...brief.layout[0]!, section: "latest" }, brief.layout[1]!],
      layout_changed: true,
    };
    const sent = (mock: ReturnType<typeof mockFetch>) =>
      JSON.parse(mock.mock.lastCall![1]!.body as string) as unknown;

    it("saves a move at once, without unsaved text, and keeps focus on the control", async () => {
      const fetchMock = mockFetch({ "/briefs/b1": brief, "PATCH /briefs/b1": moved });
      renderWithClient(<BriefView briefId="b1" />);
      fireEvent.change(await screen.findByRole("textbox", { name: /What it may suggest/ }), {
        target: { value: "My view." },
      });
      expect(screen.queryByRole("button", { name: "Reset layout" })).not.toBeInTheDocument();
      fireEvent.change(screen.getByRole("combobox", { name: "Move to section: Chart 1" }), {
        target: { value: "latest" },
      });

      const latest = screen.getByRole("region", { name: "1. Latest observation" });
      expect(await within(latest).findByTestId("chart")).toBeInTheDocument();
      expect(sent(fetchMock)).toEqual({
        layout: [
          { item: "chart-0", section: "latest", paragraph: null },
          { item: "table-M", section: "trend", paragraph: null },
        ],
      });
      expect(within(latest).getByRole("combobox")).toHaveFocus();
      expect(
        await screen.findByText("Moved Chart 1 to section 1, Latest observation, after the text."),
      ).toBeInTheDocument();
      expect(screen.getByRole("textbox", { name: /What it may suggest/ })).toHaveValue("My view.");
      expect(screen.getByRole("status")).toHaveTextContent("Unsaved changes");
    });

    it("moves one place at a time, and shows an item between paragraphs", async () => {
      const text = "First.\n\nSecond.";
      const start = {
        ...brief,
        sections: brief.sections.map((s) => (s.id === "trend" ? { ...s, text } : s)),
      };
      const between = {
        ...start,
        layout: [{ ...brief.layout[0]!, paragraph: 1 }, brief.layout[1]!],
        layout_changed: true,
      };
      const fetchMock = mockFetch({ "/briefs/b1": start, "PATCH /briefs/b1": between });
      renderWithClient(<BriefView briefId="b1" />);
      fireEvent.click(await screen.findByRole("button", { name: "Move up: Chart 1" }));

      expect(await screen.findByText("after paragraph 1 of 2")).toBeInTheDocument();
      expect(sent(fetchMock)).toEqual({
        layout: [
          { item: "chart-0", section: "trend", paragraph: 1 },
          { item: "table-M", section: "trend", paragraph: null },
        ],
      });
      const chart = screen.getByTestId("chart");
      const before = Node.DOCUMENT_POSITION_PRECEDING;
      expect(chart.compareDocumentPosition(screen.getByText("First.")) & before).toBeTruthy();
      expect(chart.compareDocumentPosition(screen.getByText("Second.")) & before).toBeFalsy();
    });

    it("resets the layout", async () => {
      const fetchMock = mockFetch({ "/briefs/b1": moved, "PATCH /briefs/b1": brief });
      renderWithClient(<BriefView briefId="b1" />);
      fireEvent.click(await screen.findByRole("button", { name: "Reset layout" }));
      expect(await screen.findByText("Layout reset.")).toBeInTheDocument();
      expect(sent(fetchMock)).toEqual({ layout: [] });
      expect(screen.queryByRole("button", { name: "Reset layout" })).not.toBeInTheDocument();
    });

    it("leaves an item where it was when a move or reset fails", async () => {
      mockFetch({
        "/briefs/b1": moved,
        "PATCH /briefs/b1": { status: 500, body: { detail: "Database is locked" } },
      });
      renderWithClient(<BriefView briefId="b1" />);
      fireEvent.click(await screen.findByRole("button", { name: "Move down: Chart 1" }));
      const latest = screen.getByRole("region", { name: "1. Latest observation" });
      expect(await within(latest).findByRole("alert")).toHaveTextContent("Database is locked");
      expect(within(latest).getByTestId("chart")).toBeInTheDocument();

      fireEvent.click(button("Reset layout"));
      await waitFor(() => expect(within(latest).queryByRole("alert")).not.toBeInTheDocument());
      expect(await screen.findByRole("alert")).toHaveTextContent("Database is locked");
    });
  });

  describe("drafting from the data", () => {
    const withShows = (text: string, left: number | null): BriefDetail => ({
      ...brief,
      sections: [
        {
          ...section("shows", "What the data shows", null),
          text,
          ai_draft:
            left === null
              ? null
              : { model: "maker/model", created_at: "2026-12-25T00:00:00Z", claims_left_out: left },
        },
      ],
    });
    const box = () => screen.getByRole("textbox", { name: /What the data shows/ });

    it("labels a draft until it is accepted", async () => {
      const fetchMock = mockFetch({
        "/briefs/b1": withShows("", null),
        "POST /briefs/b1/draft": withShows("Synthetic draft.", 1),
        "PATCH /briefs/b1": withShows("Synthetic draft.", null),
      });
      renderWithClient(<BriefView briefId="b1" />);
      fireEvent.click(await screen.findByRole("button", { name: "Draft from data" }));
      expect(await screen.findByText(/^Drafted automatically/)).toHaveTextContent(
        "1 sentence was left out because EconBrief could not check it.",
      );
      expect(box()).toHaveValue("Synthetic draft.");
      expect(button("Draft again")).toBeInTheDocument();

      fireEvent.click(button("Accept draft"));
      await waitFor(() => expect(screen.queryByText(/^Drafted auto/)).not.toBeInTheDocument());
      expect(JSON.parse(fetchMock.mock.lastCall![1]!.body as string)).toEqual({
        accept_draft: true,
      });
      expect(screen.queryByRole("button", { name: /Draft/ })).not.toBeInTheDocument();
    });

    it("drops the label, and stops offering drafts, once the text is edited", async () => {
      mockFetch({ "/briefs/b1": withShows("Synthetic draft.", 2) });
      renderWithClient(<BriefView briefId="b1" />);
      expect(await screen.findByText(/^Drafted auto/)).toHaveTextContent("2 sentences were left");
      fireEvent.change(box(), { target: { value: "My words." } });
      expect(screen.queryByText(/^Drafted auto/)).not.toBeInTheDocument();
      expect(screen.queryByRole("button", { name: /Draft|Accept/ })).not.toBeInTheDocument();
    });

    it("notes the cost of a draft of many series, without stopping it", async () => {
      const series = Array.from({ length: 7 }, (_, i) => ({
        ...brief.series[0]!,
        series_id: `s${i}`,
      }));
      mockFetch({ "/briefs/b1": { ...withShows("", null), series } });
      renderWithClient(<BriefView briefId="b1" />);
      expect(await screen.findByText(/^This brief has 7 series/)).toBeInTheDocument();
      expect(button("Draft from data")).toBeEnabled();
    });

    it("says why a draft failed", async () => {
      mockFetch({
        "/briefs/b1": withShows("", null),
        "POST /briefs/b1/draft": { status: 503, body: { detail: "Drafting is not set up." } },
      });
      renderWithClient(<BriefView briefId="b1" />);
      fireEvent.click(await screen.findByRole("button", { name: "Draft from data" }));
      expect(await screen.findByRole("alert")).toHaveTextContent("Drafting is not set up.");
    });
  });

  it("shows an error for an unknown brief", async () => {
    mockFetch({ "/briefs/x": { status: 404, body: { detail: "No brief with ID 'x'" } } });
    renderWithClient(<BriefView briefId="x" />);
    expect(await screen.findByRole("alert")).toHaveTextContent("No brief with ID 'x'");
  });
});

describe("BriefList", () => {
  it("deletes only after confirmation", async () => {
    const routes: Record<string, unknown> = {
      "/briefs": [brief],
      "DELETE /briefs/b1": { status: 204, body: null },
    };
    const fetchMock = mockFetch(routes);
    const confirm = vi.spyOn(window, "confirm").mockReturnValue(false);
    renderWithClient(<BriefList />);
    expect(await screen.findByRole("link", { name: "Synthetic brief" })).toHaveAttribute(
      "href",
      "/briefs/b1",
    );
    fireEvent.click(button("Delete Synthetic brief"));
    expect(fetchMock).toHaveBeenCalledOnce();

    confirm.mockReturnValue(true);
    routes["/briefs"] = [];
    fireEvent.click(button("Delete Synthetic brief"));
    expect(await screen.findByText(/^No briefs yet/)).toBeInTheDocument();
  });

  it("reports a failure to load or delete", async () => {
    mockFetch({
      "/briefs": [brief],
      "DELETE /briefs/b1": { status: 404, body: { detail: "No brief with ID 'b1'" } },
    });
    vi.spyOn(window, "confirm").mockReturnValue(true);
    const { unmount } = renderWithClient(<BriefList />);
    fireEvent.click(await screen.findByRole("button", { name: "Delete Synthetic brief" }));
    expect(await screen.findByRole("alert")).toHaveTextContent("No brief with ID 'b1'");
    unmount();

    mockFetch({ "/briefs": { status: 500, body: { detail: "Synthetic failure" } } });
    renderWithClient(<BriefList />);
    expect(await screen.findByRole("alert")).toHaveTextContent("Synthetic failure");
  });
});

describe("creating a brief", () => {
  const base = "/series/unemployment-rate-sa/observations";

  it("sends the view shown and opens the new brief", async () => {
    const fetchMock = mockFetch({
      [base]: observationsFor(saSeries, twoRows),
      "POST /briefs": { status: 201, body: brief },
    });
    renderWithClient(<SeriesExplorer series={[saSeries]} />);
    expect(await screen.findByRole("link", { name: "Download chart as PNG" })).toHaveAttribute(
      "href",
      "http://127.0.0.1:8000/series/unemployment-rate-sa/chart.png?start=2016-03-01",
    );
    fireEvent.click(button("Create brief"));

    await waitFor(() => expect(window.location.pathname).toBe("/briefs/b1"));
    const init = fetchMock.mock.calls.find((c) => c[1]?.method === "POST")![1]!;
    expect(JSON.parse(init.body as string)).toEqual({
      series_id: "unemployment-rate-sa",
      start: "2016-03-01",
      end: null,
      transform: "level",
    });
  });

  it("shows why a brief could not be created", async () => {
    mockFetch({
      [base]: observationsFor(saSeries, twoRows),
      "POST /briefs": { status: 422, body: { detail: "Choose a wider range." } },
    });
    renderWithClient(<SeriesExplorer series={[saSeries]} />);
    fireEvent.click(await screen.findByRole("button", { name: "Create brief" }));
    expect(await screen.findByRole("alert")).toHaveTextContent("Choose a wider range.");
  });
});
