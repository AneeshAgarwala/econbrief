import type { BriefItem, BriefSection, ItemPosition } from "@/lib/api/client";

type SectionId = BriefSection["id"];
type SectionText = { id: SectionId; text: string };

/**
 * A section's paragraphs. The Markdown export splits text the same way
 * (backend/app/services/brief_parts.py, place), so keep them in step.
 */
export function paragraphs(text: string): string[] {
  const trimmed = text.trim();
  return trimmed ? trimmed.split(/\n(?:[ \t]*\n)+/) : [];
}

const slot = (item: ItemPosition, end: number) => Math.min(item.paragraph ?? end, end);

/** A section's text and its charts and tables, in reading order. */
export function place(text: string, items: BriefItem[]): (string | BriefItem)[] {
  const parts = paragraphs(text);
  const end = parts.length;
  const out: (string | BriefItem)[] = [];
  let from = 0;
  for (const item of [...items].sort((a, b) => slot(a, end) - slot(b, end))) {
    const to = slot(item, end);
    if (to > from) out.push(parts.slice(from, to).join("\n\n"));
    from = to;
    out.push(item);
  }
  if (from < end) out.push(parts.slice(from).join("\n\n"));
  // Leave the text exactly as it was written, unless something splits it.
  return out.map((p) => (typeof p === "string" && p === parts.join("\n\n") ? text.trim() : p));
}

type Token = { section: SectionId } | { paragraph: true } | { item: string };

/** The whole brief as one list: each section's start, then its paragraphs and items. */
function tokensOf(sections: SectionText[], layout: BriefItem[]): Token[] {
  return sections.flatMap(({ id, text }) => {
    const items = layout.filter((i) => i.section === id);
    const count = paragraphs(text).length;
    const out: Token[] = [{ section: id }];
    for (let n = 0; n <= count; n++) {
      out.push(...items.filter((i) => slot(i, count) === n).map(({ item }) => ({ item })));
      if (n < count) out.push({ paragraph: true });
    }
    return out;
  });
}

function positionsOf(tokens: Token[]): ItemPosition[] {
  const out: ItemPosition[] = [];
  let section: SectionId | undefined;
  let count = 0;
  let here: ItemPosition[] = [];
  // Null keeps an item at the end of a section as its text grows.
  const finish = () =>
    here.forEach((p) => (p.paragraph = p.paragraph === count ? null : p.paragraph));
  for (const token of tokens) {
    if ("section" in token) {
      finish();
      section = token.section;
      count = 0;
      here = [];
    } else if ("paragraph" in token) {
      count++;
    } else {
      const position = { item: token.item, section: section!, paragraph: count };
      here.push(position);
      out.push(position);
    }
  }
  finish();
  return out;
}

/**
 * Move an item past the paragraph, chart, table or section start next to it.
 * Null when it is already at that end of the brief.
 */
export function step(
  sections: SectionText[],
  layout: BriefItem[],
  item: string,
  direction: "up" | "down",
): ItemPosition[] | null {
  const tokens = tokensOf(sections, layout);
  const from = tokens.findIndex((t) => "item" in t && t.item === item);
  const to = from + (direction === "up" ? -1 : 1);
  // The first section's start stays first.
  if (from < 0 || to < 1 || to >= tokens.length) return null;
  [tokens[from], tokens[to]] = [tokens[to]!, tokens[from]!];
  return positionsOf(tokens);
}

/** Move an item to the end of a section. */
export function moveToSection(
  sections: SectionText[],
  layout: BriefItem[],
  item: string,
  section: SectionId,
): ItemPosition[] {
  const moving = layout.find((i) => i.item === item);
  if (!moving) return layout;
  const rest = layout.filter((i) => i.item !== item);
  return positionsOf(tokensOf(sections, [...rest, { ...moving, section, paragraph: null }]));
}

/** Where an item is among its section's paragraphs, in words. */
export function describePlace(position: ItemPosition, text: string): string {
  const count = paragraphs(text).length;
  const n = slot(position, count);
  if (count === 0) return "no text yet";
  if (n === count) return "after the text";
  return n === 0 ? "before the text" : `after paragraph ${n} of ${count}`;
}
