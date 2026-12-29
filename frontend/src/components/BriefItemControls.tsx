import type { BriefItem, BriefSection } from "@/lib/api/client";
import { describePlace, step } from "@/lib/brief-layout";

import { ErrorMessage } from "./QueryStatus";

const buttonClass =
  "scroll-mt-24 rounded border border-zinc-300 px-2 py-1 font-medium hover:border-zinc-500 " +
  "aria-disabled:cursor-not-allowed aria-disabled:border-dashed aria-disabled:text-zinc-600 " +
  "dark:border-zinc-700 dark:aria-disabled:text-zinc-400";

export type Move = "up" | "down" | BriefSection["id"];

type Props = {
  /** Next.js keeps earlier pages in the document, so element IDs must differ between briefs. */
  briefId: string;
  item: BriefItem;
  name: string;
  /** Every section, with the text on screen. */
  sections: BriefSection[];
  layout: BriefItem[];
  error: Error | null;
  /** The control's element ID is given, so that focus can return to it after the move. */
  onMove: (to: Move, controlId: string) => void;
};

/** Moves a chart or table within the brief (Spec.md BRIEF-8). */
export function BriefItemControls({ briefId, item, name, sections, layout, error, onMove }: Props) {
  const text = sections.find((s) => s.id === item.section)?.text ?? "";
  return (
    <div className="flex flex-col gap-2 text-sm print:hidden">
      <div
        role="group"
        aria-label={`Position of ${name}`}
        className="flex flex-wrap items-center gap-2"
      >
        {(["up", "down"] as const).map((direction) => {
          const id = `${briefId}-${item.item}-${direction}`;
          const possible = step(sections, layout, item.item, direction) !== null;
          return (
            // aria-disabled rather than disabled, so that focus is not lost at either end.
            <button
              key={direction}
              id={id}
              type="button"
              aria-disabled={!possible}
              aria-label={`Move ${direction}: ${name}`}
              onClick={() => {
                if (possible) onMove(direction, id);
              }}
              className={buttonClass}
            >
              Move {direction}
            </button>
          );
        })}
        <label className="flex items-center gap-2">
          <span className="text-zinc-600 dark:text-zinc-400">Section</span>
          <select
            id={`${briefId}-${item.item}-section`}
            aria-label={`Move to section: ${name}`}
            value={item.section}
            onChange={(e) => onMove(e.target.value as BriefSection["id"], e.target.id)}
            className="max-w-56 scroll-mt-24 rounded border border-zinc-300 px-2 py-1 dark:border-zinc-700 dark:bg-zinc-900"
          >
            {sections.map((s, i) => (
              <option key={s.id} value={s.id}>
                {i + 1}. {s.title}
              </option>
            ))}
          </select>
        </label>
        <span className="text-zinc-600 dark:text-zinc-400">{describePlace(item, text)}</span>
      </div>
      {error && <ErrorMessage error={error} />}
    </div>
  );
}
