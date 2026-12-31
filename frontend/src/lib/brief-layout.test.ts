import type { BriefItem, BriefSection, ItemPosition } from "@/lib/api/client";

import { describePlace, moveToSection, paragraphs, place, step } from "./brief-layout";

type SectionId = BriefSection["id"];

const at = (item: string, section: SectionId, paragraph: number | null = null): BriefItem => ({
  item,
  section,
  paragraph,
  kind: "chart",
  index: 0,
});
const sections: { id: SectionId; text: string }[] = [
  { id: "latest", text: "One.\n\nTwo." },
  { id: "trend", text: "Three." },
  { id: "suggests", text: "" },
];
const short = (positions: ItemPosition[] | null) =>
  positions?.map((p) => [p.item, p.section, p.paragraph]);

/** Press the same button until it stops, and list every place passed. */
function walk(layout: BriefItem[], item: string, direction: "up" | "down") {
  const seen: unknown[] = [];
  for (;;) {
    const next = step(sections, layout, item, direction);
    if (!next) return seen;
    layout = next.map((p) => at(p.item, p.section, p.paragraph));
    seen.push(short(next.filter((p) => p.item === item))![0]!.slice(1));
  }
}

describe("brief layout", () => {
  it("splits text on blank lines", () => {
    expect(paragraphs("\nOne.\n \n\nTwo,\nstill two.\n")).toEqual(["One.", "Two,\nstill two."]);
    expect(paragraphs("  ")).toEqual([]);
  });

  it("puts items among the paragraphs, and past the end after them", () => {
    const [a, b, c, d] = [
      at("a", "trend", 0),
      at("b", "trend", 1),
      at("c", "trend"),
      at("d", "trend", 9),
    ];
    expect(place("One.\n\nTwo.\n\nThree.", [c, b, d, a])).toEqual([
      a,
      "One.",
      b,
      "Two.\n\nThree.",
      c,
      d,
    ]);
    expect(place("One.\n\n\nTwo.", [c])).toEqual(["One.\n\n\nTwo.", c]); // spacing kept
    expect(place("", [a])).toEqual([a]);
  });

  it("steps through every place in the brief, in both directions", () => {
    expect(walk([at("a", "latest", 0)], "a", "down")).toEqual([
      ["latest", 1],
      ["latest", null],
      ["trend", 0],
      ["trend", null],
      ["suggests", null],
    ]);
    expect(walk([at("a", "suggests")], "a", "up")).toEqual([
      ["trend", null],
      ["trend", 0],
      ["latest", null],
      ["latest", 1],
      ["latest", 0],
    ]);
  });

  it("swaps with an item beside it", () => {
    const layout = [at("a", "trend"), at("b", "trend")];
    expect(short(step(sections, layout, "b", "up"))).toEqual([
      ["b", "trend", null],
      ["a", "trend", null],
    ]);
    expect(step(sections, layout, "missing", "up")).toBeNull();
  });

  it("moves to the end of a section, after what is there", () => {
    const layout = [at("a", "latest", 1), at("b", "trend")];
    expect(short(moveToSection(sections, layout, "a", "trend"))).toEqual([
      ["b", "trend", null],
      ["a", "trend", null],
    ]);
    expect(moveToSection(sections, layout, "missing", "trend")).toBe(layout);
  });

  it("says where an item is", () => {
    expect(describePlace(at("a", "latest", 0), "One.\n\nTwo.")).toBe("before the text");
    expect(describePlace(at("a", "latest", 1), "One.\n\nTwo.")).toBe("after paragraph 1 of 2");
    expect(describePlace(at("a", "latest", 7), "One.\n\nTwo.")).toBe("after the text");
    expect(describePlace(at("a", "suggests"), "")).toBe("no text yet");
  });
});
