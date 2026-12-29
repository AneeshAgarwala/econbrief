"use client";

import Link from "next/link";
import { Fragment, useEffect, useRef, useState } from "react";

import {
  type BriefDetail,
  type BriefItem,
  type BriefSection,
  briefExportUrl,
  type ItemPosition,
} from "@/lib/api/client";
import { useBrief, useDraftFacts, useUpdateBrief } from "@/lib/api/queries";
import { describePlace, moveToSection, place, step } from "@/lib/brief-layout";
import { formatDate, frequencyLabel } from "@/lib/format";
import { usePageTitle } from "@/lib/use-page-title";

import { BriefItemControls, type Move } from "./BriefItemControls";
import { BriefSeriesList } from "./BriefSeriesList";
import { CombinedTable } from "./CombinedTable";
import { ErrorMessage, Loading } from "./QueryStatus";
import { SeriesChart } from "./SeriesChart";

const buttonClass =
  "rounded border border-zinc-300 px-3 py-1.5 font-medium hover:border-zinc-500 " +
  "disabled:opacity-60 dark:border-zinc-700";

export function BriefView({ briefId }: { briefId: string }) {
  const { data, error, isPending } = useBrief(briefId);
  usePageTitle(data?.title);
  if (isPending) return <Loading label="brief" />;
  if (error) return <ErrorMessage error={error} />;
  return <BriefEditor key={data.id} brief={data} />;
}

/**
 * A brief to edit, save, download and print (Spec.md BRIEF-3, BRIEF-4). Printing leaves out
 * the controls, so "Save as PDF" in the browser's print dialog gives the finished brief.
 */
function BriefEditor({ brief }: { brief: BriefDetail }) {
  const [title, setTitle] = useState(brief.title);
  const [texts, setTexts] = useState<Record<string, string>>({});
  const update = useUpdateBrief(brief.id);
  const layout = useLayout(brief, texts, update.isPending);

  // Only what differs from the saved brief.
  const changed = Object.fromEntries(
    brief.sections
      .filter((s) => (texts[s.id] ?? s.text) !== s.text)
      .map((s) => [s.id, texts[s.id]!]),
  );
  const dirty = title.trim() !== brief.title || Object.keys(changed).length > 0;

  const hasEdits = brief.sections.some(
    (s) => s.generated_text !== null && (texts[s.id] ?? s.text) !== s.generated_text,
  );

  /** The filled-in text is new, so keep only what the user has written. */
  function seriesChanged(next: BriefDetail) {
    if (title === brief.title) setTitle(next.title);
    setTexts((now) =>
      Object.fromEntries(
        Object.entries(now).filter(([id, text]) => {
          const before = brief.sections.find((s) => s.id === id);
          return text !== before?.text && text !== before?.generated_text;
        }),
      ),
    );
  }

  useEffect(() => {
    if (!dirty) return;
    const warn = (e: BeforeUnloadEvent) => e.preventDefault();
    window.addEventListener("beforeunload", warn);
    return () => window.removeEventListener("beforeunload", warn);
  }, [dirty]);

  return (
    <article className="flex flex-col gap-6">
      <nav
        aria-label="Breadcrumb"
        className="text-sm text-zinc-600 print:hidden dark:text-zinc-400"
      >
        <Link href="/briefs" className="hover:underline">
          Briefs
        </Link>
      </nav>

      <header className="flex flex-col gap-2">
        <h1 className="sr-only text-2xl font-semibold print:not-sr-only">{title}</h1>
        <label className="flex flex-col gap-1 text-sm print:hidden">
          <span className="text-zinc-600 dark:text-zinc-400">Title</span>
          <input
            value={title}
            maxLength={200}
            onChange={(e) => setTitle(e.target.value)}
            className="rounded border border-zinc-300 px-3 py-2 text-xl font-semibold dark:border-zinc-700 dark:bg-zinc-900"
          />
        </label>
        <p className="text-sm text-zinc-600 dark:text-zinc-400">
          Created with EconBrief on {formatDate(brief.created_at)}. Figures are as retrieved then,
          or when a series was added, and may since have been revised.
        </p>
        {brief.guidance_awaiting_review && (
          <p className="rounded border border-amber-300 bg-amber-50 p-3 text-sm text-amber-900">
            Draft guidance. The definition and context below have not yet been reviewed against
            their official sources.
          </p>
        )}
        {brief.data_changed && (
          <p
            role="note"
            className="rounded border border-amber-300 bg-amber-50 p-3 text-sm text-amber-900 print:hidden"
          >
            Newer or revised figures are available. This brief keeps the ones it was saved with.{" "}
            {brief.series.length > 1 ? (
              "To use the new ones, remove a series and add it again."
            ) : (
              <>
                To use the new ones,{" "}
                <Link href={`/indicators/${brief.indicator_id}`} className="underline">
                  open the indicator
                </Link>{" "}
                and create another brief.
              </>
            )}
          </p>
        )}
      </header>

      <div className="sticky top-0 z-10 flex flex-wrap items-center gap-3 border-b border-zinc-200 bg-background py-3 text-sm print:hidden dark:border-zinc-800">
        <button
          type="button"
          disabled={!dirty || title.trim() === "" || update.isPending || layout.busy}
          onClick={() => update.mutate({ title, sections: changed })}
          className={buttonClass}
        >
          Save
        </button>
        {dirty ? (
          <span className="text-zinc-600 dark:text-zinc-400">Save to download Markdown</span>
        ) : (
          <a href={briefExportUrl(brief.id)} className={buttonClass}>
            Download Markdown
          </a>
        )}
        <button type="button" onClick={() => window.print()} className={buttonClass}>
          Print or save as PDF
        </button>
        <span role="status">
          {update.isPending ? "Saving…" : dirty ? "Unsaved changes" : "All changes saved"}
        </span>
      </div>
      {update.error && <ErrorMessage error={update.error} />}

      <BriefSeriesList brief={brief} hasEdits={hasEdits} onChanged={seriesChanged} />

      <div className="flex flex-col gap-2 text-sm empty:hidden print:hidden">
        {brief.layout_changed && (
          <button type="button" onClick={layout.reset} className={`self-start ${buttonClass}`}>
            Reset layout
          </button>
        )}
        {layout.resetError && <ErrorMessage error={layout.resetError} />}
      </div>
      <p aria-live="polite" className="sr-only">
        {layout.message}
      </p>

      {brief.sections.map((section, i) => (
        <Section
          key={section.id}
          number={i + 1}
          section={section}
          text={texts[section.id] ?? section.text}
          onChange={(text) => setTexts({ ...texts, [section.id]: text })}
          items={brief.layout.filter((item) => item.section === section.id)}
          renderItem={(item) => (
            <div className="flex flex-col gap-2">
              <BriefItemControls
                briefId={brief.id}
                item={item}
                name={itemName(brief, item)}
                sections={layout.sections}
                layout={brief.layout}
                error={layout.errorFor(item.item)}
                onMove={(to, controlId) => layout.move(item, to, controlId)}
              />
              <Item brief={brief} item={item} />
            </div>
          )}
        >
          {section.id === "shows" && (
            <DraftFacts
              briefId={brief.id}
              seriesCount={brief.series.length}
              section={section}
              text={texts.shows ?? section.text}
              onDrafted={() =>
                setTexts((now) =>
                  Object.fromEntries(Object.entries(now).filter(([id]) => id !== "shows")),
                )
              }
            />
          )}
        </Section>
      ))}
    </article>
  );
}

function itemName(brief: BriefDetail, item: BriefItem): string {
  if (item.kind === "table") {
    return `${frequencyLabel(brief.tables[item.index]?.frequency ?? "")} table`;
  }
  const title = brief.charts[item.index]?.title as { text?: string } | undefined;
  return title?.text ? `Chart, ${title.text}` : `Chart ${item.index + 1}`;
}

/** Moving charts and tables. Each move is saved at once, without the user's unsaved text. */
function useLayout(brief: BriefDetail, texts: Record<string, string>, saving: boolean) {
  const save = useUpdateBrief(brief.id);
  const [message, setMessage] = useState("");
  const [moved, setMoved] = useState<string | null>(null);
  const focusId = useRef<string | null>(null);
  const sections = brief.sections.map((s) => ({ ...s, text: texts[s.id] ?? s.text }));
  const busy = save.isPending || saving;

  // A moved item is drawn again in its new place, so put focus back on the control used.
  useEffect(() => {
    if (focusId.current) document.getElementById(focusId.current)?.focus();
    focusId.current = null;
  }, [brief.layout]);

  function send(layout: ItemPosition[], item: string | null, done: (next: BriefDetail) => string) {
    setMoved(item);
    setMessage("");
    save.mutate(
      {
        layout: layout.map(({ item, section, paragraph }) => ({ item, section, paragraph })),
      },
      {
        onSuccess: (next) => setMessage(done(next)),
        onError: () => (focusId.current = null),
      },
    );
  }

  return {
    sections,
    busy,
    message,
    resetError: moved === null ? save.error : null,
    errorFor: (item: string) => (moved === item ? save.error : null),
    reset: () => {
      if (!busy) send([], null, () => "Layout reset.");
    },
    move: (item: BriefItem, to: Move, controlId: string) => {
      const layout =
        to === "up" || to === "down"
          ? step(sections, brief.layout, item.item, to)
          : moveToSection(sections, brief.layout, item.item, to);
      if (busy || !layout) return;
      focusId.current = controlId;
      send(layout, item.item, (next) => {
        const now = next.layout.find((i) => i.item === item.item)!;
        const number = sections.findIndex((s) => s.id === now.section);
        const { title, text } = sections[number]!;
        return `Moved ${itemName(next, now)} to section ${number + 1}, ${title}, ${describePlace(now, text)}.`;
      });
    },
  };
}

/** Above this many series, drafting comes with a note about its cost. It is not a limit. */
const MANY_SERIES = 6;

/**
 * Drafts "What the data shows" with a model (Spec.md AI-1, AI-4). Offered only while the
 * section is empty or holds an untouched draft, so it never replaces the user's words.
 */
function DraftFacts({
  briefId,
  seriesCount,
  section,
  text,
  onDrafted,
}: {
  briefId: string;
  seriesCount: number;
  section: BriefSection;
  text: string;
  onDrafted: () => void;
}) {
  const draft = useDraftFacts(briefId);
  const accept = useUpdateBrief(briefId);
  const info = text === section.text ? section.ai_draft : null;
  const free = info !== null || (text.trim() === "" && section.text.trim() === "");
  return (
    <div className="flex flex-col gap-3 text-sm">
      {info && (
        <p className="text-amber-800 dark:text-amber-200">
          Drafted automatically from the data. Review before use.
          <span className="print:hidden">
            {" "}
            Written by {info.model}, and each sentence checked against this brief&apos;s figures.
            {info.claims_left_out > 0 &&
              ` ${info.claims_left_out} ${info.claims_left_out === 1 ? "sentence was" : "sentences were"} left out because EconBrief could not check ${info.claims_left_out === 1 ? "it" : "them"}.`}{" "}
            Edit or accept the draft to remove this label.
          </span>
        </p>
      )}
      {free && (
        <div className="flex flex-wrap items-center gap-3 print:hidden">
          {info && (
            <button
              type="button"
              disabled={accept.isPending || draft.isPending}
              onClick={() => accept.mutate({ accept_draft: true })}
              className={buttonClass}
            >
              Accept draft
            </button>
          )}
          <button
            type="button"
            disabled={draft.isPending || accept.isPending}
            onClick={() => draft.mutate(undefined, { onSuccess: onDrafted })}
            className={buttonClass}
          >
            {info ? "Draft again" : "Draft from data"}
          </button>
          <span role={draft.isPending ? "status" : undefined}>
            {draft.isPending
              ? "Drafting. This can take up to a minute…"
              : "Sends this brief's figures to an AI model, never your own text."}
          </span>
        </div>
      )}
      {free && seriesCount > MANY_SERIES && (
        <p className="print:hidden">
          This brief has {seriesCount} series. Each one adds to the cost, time and length of a
          draft.
        </p>
      )}
      {(draft.error ?? accept.error) && <ErrorMessage error={(draft.error ?? accept.error)!} />}
    </div>
  );
}

const HINTS: Partial<Record<BriefSection["id"], string>> = {
  shows: "Facts you can read from the chart and table, without explaining them.",
  suggests: "Your interpretation. EconBrief never writes this section.",
  limitations: "What the data cannot tell you, and what you would check next.",
};

function Section({
  number,
  section,
  text,
  onChange,
  items,
  renderItem,
  children,
}: {
  number: number;
  section: BriefSection;
  text: string;
  onChange: (text: string) => void;
  /** The charts and tables in this section. */
  items: BriefItem[];
  renderItem: (item: BriefItem) => React.ReactNode;
  children?: React.ReactNode;
}) {
  const [editing, setEditing] = useState(false);
  const generated = section.generated_text;
  const edited = generated !== null && text !== generated;
  const open = generated === null || editing;
  const headingId = `section-${section.id}`;
  const hint = HINTS[section.id];
  const textClass = `break-words whitespace-pre-wrap ${open ? "hidden print:block" : ""}`;
  return (
    <section aria-labelledby={headingId} className="flex flex-col gap-3">
      <div className="flex items-baseline justify-between gap-4">
        <h2 id={headingId} className="text-lg font-semibold">
          {number}. {section.title}
        </h2>
        {generated !== null && (
          <div className="flex gap-3 text-sm print:hidden">
            {edited && (
              <button
                type="button"
                onClick={() => onChange(generated)}
                aria-label={`Restore the original text of ${section.title}`}
                className="underline underline-offset-2"
              >
                Restore original
              </button>
            )}
            <button
              type="button"
              aria-expanded={editing}
              onClick={() => setEditing(!editing)}
              aria-label={`${editing ? "Finish editing" : "Edit"} ${section.title}`}
              className="underline underline-offset-2"
            >
              {editing ? "Done" : "Edit"}
            </button>
          </div>
        )}
      </div>
      {edited && (
        <p className="text-sm text-amber-800 dark:text-amber-200">
          Edited by the author. EconBrief did not write or check this version.
        </p>
      )}
      {open && (
        <>
          {hint && (
            <p
              id={`${headingId}-hint`}
              className="text-sm text-zinc-600 print:hidden dark:text-zinc-400"
            >
              {hint}
            </p>
          )}
          <textarea
            aria-labelledby={headingId}
            aria-describedby={hint && `${headingId}-hint`}
            value={text}
            maxLength={20000}
            rows={generated === null ? 6 : 10}
            onChange={(e) => onChange(e.target.value)}
            className="rounded border border-zinc-300 p-3 print:hidden dark:border-zinc-700 dark:bg-zinc-900"
          />
        </>
      )}
      {children}
      {/* While the text is being edited, only print shows it here, around the charts and tables. */}
      <div className="flex flex-col gap-6" data-testid={`text-${section.id}`}>
        {!text.trim() && <p className={textClass}>Not written yet.</p>}
        {place(text, items).map((piece, i) =>
          typeof piece === "string" ? (
            <p key={`text-${i}`} className={textClass}>
              {piece}
            </p>
          ) : (
            <Fragment key={piece.item}>{renderItem(piece)}</Fragment>
          ),
        )}
      </div>
    </section>
  );
}

function Item({ brief, item }: { brief: BriefDetail; item: BriefItem }) {
  if (item.kind === "table") {
    const table = brief.tables[item.index];
    return table && <CombinedTable table={table} scroll={false} />;
  }
  const chart = brief.charts[item.index];
  return (
    chart && (
      <div className="break-inside-avoid">
        <SeriesChart spec={chart} />
      </div>
    )
  );
}
