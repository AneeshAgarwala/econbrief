"""Creating, editing and exporting indicator briefs (Spec.md BRIEF-1 to BRIEF-8)."""

import io
import json
import logging
import re
import zipfile
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, date, datetime
from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Brief, Indicator, LlmDraft
from app.schemas.briefs import (
    AiDraftInfo,
    BriefCreate,
    BriefDetail,
    BriefFromComparison,
    BriefItem,
    BriefPart,
    BriefSection,
    BriefSeries,
    BriefSnapshot,
    BriefSummary,
    BriefUpdate,
    ItemPosition,
    SectionId,
    SeriesChoice,
)
from app.schemas.catalogue import ObservationRow, SeriesObservations
from app.schemas.comparisons import CombinedTable
from app.services import brief_parts, comparisons, custom_comparisons
from app.services.brief_text import generated_sections
from app.services.catalogue import NotFoundError, as_utc, short_date
from app.services.catalogue_data import label_frequency
from app.services.chart_export import ChartFormat, render_chart
from app.services.comparisons_data import Axes
from app.services.guidance import build_guidance
from app.services.llm.drafting import CheckedDraft
from app.services.series import csv_export, get_observations, load_series, transformed_rows
from app.services.transforms import Transformation

TABLE_PERIODS = 12

logger = logging.getLogger(__name__)

# Given the brief's series by name.
Drafter = Callable[[dict[str, SeriesObservations]], CheckedDraft]

SECTION_TITLES = {
    SectionId.OVERVIEW: "Indicator overview and definition",
    SectionId.LATEST: "Latest observation and recent change",
    SectionId.TREND: "Historical trend",
    SectionId.CONTEXT: "Context and methodology",
    SectionId.SHOWS: "What the data shows",
    SectionId.SUGGESTS: "What it may suggest",
    SectionId.LIMITATIONS: "Limitations and open questions",
    SectionId.SOURCES: "Sources and references",
}


class EmptyBriefError(ValueError):
    """Raised when the view to make a brief from has no observations."""


class SectionInUseError(ValueError):
    """Raised rather than replace text the user has written or accepted."""


class BriefSeriesError(ValueError):
    """Raised when a series cannot be added to or removed from a brief."""


class BriefLayoutError(ValueError):
    """Raised when a layout names a chart or table twice, or one that is not in the brief."""


class NothingPassedError(RuntimeError):
    """Raised when no sentence of a draft could be checked against the data."""


@dataclass(frozen=True)
class BriefExport:
    filename: str
    content: bytes


def create_brief(session: Session, request: BriefCreate) -> BriefDetail:
    """Fill in the template from the view shown, and save it."""
    part = _build_part(
        session, request.series_id, request.transform, request.start, request.end, None
    )
    return _save_new(session, [part], two_axes=False)


def create_from_comparison(session: Session, request: BriefFromComparison) -> BriefDetail:
    """A brief of every series in a comparison, with the same chart."""
    view = (
        comparisons.find_view(request.comparison_id, request.view)
        if request.comparison_id
        else custom_comparisons.find_view(session, request.series, request.view)
    )
    parts = [
        _build_part(session, m.series_id, m.transformation, request.start, request.end, m.label)
        for m in view.members
    ]
    return _save_new(session, parts, two_axes=view.axes is Axes.DUAL)


def _build_part(
    session: Session,
    series_id: str,
    transform: Transformation,
    start: date | None,
    end: date | None,
    label: str | None,
) -> BriefPart:
    data = get_observations(session, series_id, start, end, transform)
    if not any(r.value is not None for r in data.observations):
        raise EmptyBriefError(
            f"There are no observations of {label or data.series.name} in this range. "
            "Choose a wider range."
        )
    series, indicator, _ = load_series(session, series_id)
    guidance = build_guidance(
        indicator.id, {s.id: label_frequency(s.id, s.frequency) for s in indicator.series}
    )
    history = transformed_rows(session, series, transform, None, end)
    return BriefPart(
        data=data,
        generated=generated_sections(data, history, guidance),
        guidance_awaiting_review=guidance.awaiting_review,
        label=label,
    )


def _save_new(session: Session, parts: list[BriefPart], two_axes: bool) -> BriefDetail:
    now = datetime.now(UTC)
    brief = Brief(
        id=uuid4().hex,
        indicator_id=parts[0].data.indicator_id,
        title=brief_parts.title(parts),
        created_at=now,
        updated_at=now,
        snapshot=brief_parts.snapshot_of(parts, two_axes).model_dump_json(),
        texts="{}",
    )
    session.add(brief)
    session.commit()
    return _detail(session, brief)


def add_series(session: Session, brief_id: str, choice: SeriesChoice) -> BriefDetail:
    """Add a series over the brief's range, with its figures as they are now.

    The series already in the brief keep the figures they were saved with.
    """
    brief = _load(session, brief_id)
    snapshot = _snapshot(brief)
    parts = brief_parts.parts_of(snapshot)
    if (choice.series_id, choice.transform) in [brief_parts.key(p) for p in parts]:
        raise BriefSeriesError("This series is already in the brief.")
    start, end = brief_parts.brief_range(parts)
    part = _build_part(session, choice.series_id, choice.transform, start, end, None)
    part.chart = brief_parts.chart_for(part, parts, snapshot.two_axes)
    return _change_series(session, brief, snapshot, [*parts, part])


def remove_series(session: Session, brief_id: str, choice: SeriesChoice) -> BriefDetail:
    brief = _load(session, brief_id)
    snapshot = _snapshot(brief)
    parts = brief_parts.parts_of(snapshot)
    left = [p for p in parts if brief_parts.key(p) != (choice.series_id, choice.transform)]
    if len(left) == len(parts):
        raise NotFoundError("This series is not in the brief.")
    if not left:
        raise BriefSeriesError("A brief needs at least one series. Delete the brief instead.")
    if _current_draft(session, brief):
        # An unreviewed draft would go on describing a series that is no longer here.
        texts = _texts(brief)
        texts.pop(SectionId.SHOWS)
        brief.texts = json.dumps(texts, ensure_ascii=False)
    return _change_series(session, brief, snapshot, left)


def _change_series(
    session: Session, brief: Brief, before: BriefSnapshot, after: list[BriefPart]
) -> BriefDetail:
    if brief.title == brief_parts.title(brief_parts.parts_of(before)):  # not changed by the user
        brief.title = brief_parts.title(after)
    snapshot = brief_parts.snapshot_of(after, before.two_axes)
    brief.snapshot = brief_parts.with_layout(snapshot, before.layout).model_dump_json()
    brief.indicator_id = after[0].data.indicator_id
    brief.updated_at = datetime.now(UTC)
    session.commit()
    return _detail(session, brief)


def list_briefs(session: Session) -> list[BriefSummary]:
    """Every saved brief, most recently changed first."""
    rows = session.execute(
        select(Brief, Indicator.name)
        .join(Indicator, Brief.indicator_id == Indicator.id)
        .order_by(Brief.updated_at.desc(), Brief.id)
    )
    return [_summary(brief, name) for brief, name in rows]


def get_brief(session: Session, brief_id: str) -> BriefDetail:
    return _detail(session, _load(session, brief_id))


def update_brief(session: Session, brief_id: str, changes: BriefUpdate) -> BriefDetail:
    """Save the user's text and layout. Generated text sent back unchanged is not stored."""
    brief = _load(session, brief_id)
    snapshot = _snapshot(brief)
    if changes.layout is not None:
        _check_layout(snapshot, changes.layout)
        brief.snapshot = brief_parts.with_layout(snapshot, changes.layout).model_dump_json()
    generated = brief_parts.generated_text(brief_parts.parts_of(snapshot))
    texts = _texts(brief)
    for section, text in changes.sections.items():
        if text == generated.get(section, ""):
            texts.pop(section, None)
        else:
            texts[section] = text
    brief.texts = json.dumps(texts, ensure_ascii=False)
    if changes.accept_draft and (draft := _current_draft(session, brief)):
        draft.accepted_at = datetime.now(UTC)
    if changes.title is not None:
        brief.title = changes.title
    brief.updated_at = datetime.now(UTC)
    session.commit()
    return _detail(session, brief)


def _check_layout(snapshot: BriefSnapshot, layout: list[ItemPosition]) -> None:
    names = [p.item for p in layout]
    known = {i.item for i in brief_parts.items(snapshot)}
    if unknown := [n for n in names if n not in known]:
        raise BriefLayoutError(f"This brief has no chart or table called {unknown[0]!r}.")
    if len(set(names)) < len(names):
        raise BriefLayoutError("A chart or table can only be in one place.")


def delete_brief(session: Session, brief_id: str) -> None:
    session.delete(_load(session, brief_id))
    session.commit()


def draft_facts(session: Session, brief_id: str, drafter: Drafter) -> BriefDetail:
    """Draft "What the data shows" from the brief's own figures (Spec.md AI-1 to AI-5).

    Only sentences that passed the checker are put in the brief. Every draft is recorded.
    """
    brief = _load(session, brief_id)
    _check_free(session, brief)
    parts = brief_parts.parts_of(_snapshot(brief))
    data = dict(zip(brief_parts.labels(parts), [p.data for p in parts], strict=True))
    session.commit()  # the model takes a while, so do not hold the database meanwhile
    result = drafter(data)

    left_out = [c for c in result.claims if not c.ok]
    if left_out:
        logger.warning(
            "Draft for brief %s: left out %d of %d claims: %s",
            brief_id,
            len(left_out),
            len(result.claims),
            [c.problems for c in left_out],
        )
    session.expire_all()
    brief = _load(session, brief_id)
    _check_free(session, brief)  # the user may have written something in the meantime
    now_in = [brief_parts.key(p) for p in brief_parts.parts_of(_snapshot(brief))]
    if now_in != [brief_parts.key(p) for p in parts]:
        raise SectionInUseError("The brief's series changed while drafting. Draft again.")
    now = datetime.now(UTC)
    session.add(
        LlmDraft(
            id=uuid4().hex,
            brief_id=brief_id,
            created_at=now,
            model_id=result.reply.model,
            prompt_version=result.prompt_version,
            input_hash=result.input_hash,
            claims=json.dumps(
                [c.claim.model_dump() | {"problems": c.problems} for c in result.claims],
                ensure_ascii=False,
            ),
            text=result.text,
            cost_usd=result.reply.cost_usd,
        )
    )
    if result.text:
        brief.texts = json.dumps(_texts(brief) | {SectionId.SHOWS: result.text}, ensure_ascii=False)
        brief.updated_at = now
    session.commit()
    if not result.text:
        raise NothingPassedError(
            "No sentence in the draft could be checked against the data, so none is shown. "
            "Try again, or write this section yourself."
        )
    return _detail(session, brief)


def _check_free(session: Session, brief: Brief) -> None:
    text = _texts(brief).get(SectionId.SHOWS, "")
    if text.strip() and _current_draft(session, brief) is None:
        raise SectionInUseError(
            "This section already has your text. Clear it and save before drafting."
        )


def _current_draft(session: Session, brief: Brief) -> LlmDraft | None:
    """The draft that is in the brief as it was written: neither edited nor accepted."""
    draft = session.scalars(
        select(LlmDraft)
        .where(LlmDraft.brief_id == brief.id, LlmDraft.text != "")
        .order_by(LlmDraft.created_at.desc())
        .limit(1)
    ).first()
    if draft is None or draft.accepted_at or draft.text != _texts(brief).get(SectionId.SHOWS):
        return None
    return draft


def _ai_draft(draft: LlmDraft | None) -> AiDraftInfo | None:
    if draft is None:
        return None
    return AiDraftInfo(
        model=draft.model_id,
        created_at=as_utc(draft.created_at),
        claims_left_out=sum(bool(c["problems"]) for c in json.loads(draft.claims)),
    )


def _load(session: Session, brief_id: str) -> Brief:
    brief = session.get(Brief, brief_id)
    if brief is None:
        raise NotFoundError(f"No brief with ID {brief_id!r}")
    return brief


def _snapshot(brief: Brief) -> BriefSnapshot:
    return BriefSnapshot.model_validate_json(brief.snapshot)


def _texts(brief: Brief) -> dict[str, str]:
    texts: dict[str, str] = json.loads(brief.texts)
    return texts


def _summary(brief: Brief, indicator_name: str) -> BriefSummary:
    return BriefSummary(
        id=brief.id,
        title=brief.title,
        indicator_id=brief.indicator_id,
        indicator_name=indicator_name,
        created_at=as_utc(brief.created_at),
        updated_at=as_utc(brief.updated_at),
    )


def _detail(session: Session, brief: Brief) -> BriefDetail:
    snapshot = _snapshot(brief)
    parts = brief_parts.parts_of(snapshot)
    layout = brief_parts.items(snapshot)
    texts = _texts(brief)
    all_generated = brief_parts.generated_text(parts)
    ai_draft = _ai_draft(_current_draft(session, brief))
    sections = []
    for section, title in SECTION_TITLES.items():
        generated = all_generated.get(section)
        sections.append(
            BriefSection(
                id=section,
                title=title,
                text=texts.get(section, generated or ""),
                generated_text=generated,
                edited=generated is not None and section in texts,
                ai_draft=ai_draft if section is SectionId.SHOWS else None,
            )
        )
    return BriefDetail(
        **_summary(brief, snapshot.data.indicator_name).model_dump(),
        sections=sections,
        series=[
            BriefSeries(
                series_id=p.data.series.id,
                transform=p.data.transformation.id,
                label=label,
                subtitle=p.data.subtitle,
                indicator_id=p.data.indicator_id,
                retrieved_at=p.data.series.last_retrieved_at,
            )
            for label, p in zip(brief_parts.labels(parts), parts, strict=True)
        ],
        charts=list(brief_parts.charts(snapshot).values()),
        tables=brief_parts.tables(parts, TABLE_PERIODS),
        layout=layout,
        layout_changed=layout != brief_parts.items(snapshot.model_copy(update={"layout": []})),
        guidance_awaiting_review=any(p.guidance_awaiting_review for p in parts),
        data_changed=any(_data_changed(session, p.data) for p in parts),
    )


def _data_changed(session: Session, data: SeriesObservations) -> bool:
    """Whether the brief's view would now show other figures: new periods or revisions."""
    series, _, _ = load_series(session, data.series.id)
    now = transformed_rows(session, series, data.transformation.id, data.start, data.end)

    def figures(rows: list[ObservationRow]) -> list[tuple[object, ...]]:
        return [(r.period_start, r.value) for r in rows]

    return figures(now) != figures(data.observations)


def to_markdown(brief: BriefDetail, chart_files: list[str], csv_files: list[str]) -> str:
    """The brief as Markdown, with every section, chart, table and reference."""
    parts = [
        f"# {brief.title}",
        f"*Created with EconBrief on {short_date(brief.created_at.date())}. Figures are as "
        "retrieved then, or when a series was added, and may since have been revised.*",
    ]
    if brief.guidance_awaiting_review:
        parts.append(
            "> **Draft guidance.** The definition and context below have not yet been reviewed "
            "against their official sources."
        )
    for number, section in enumerate(brief.sections, start=1):
        parts.append(f"## {number}. {section.title}")
        if section.edited:
            parts.append("*Edited by the author. EconBrief did not write or check this version.*")
        if section.ai_draft:
            parts.append(
                "*Drafted automatically from the data, and not yet reviewed by the author.*"
            )
        if not section.text.strip():
            parts.append("*Not written yet.*")
        here = [i for i in brief.layout if i.section is section.id]
        for piece in brief_parts.place(section.text, here):
            parts += (
                [piece] if isinstance(piece, str) else _markdown_item(brief, piece, chart_files)
            )
        if section.id is SectionId.TREND:
            links = ", ".join(f"[{f}]({f})" for f in csv_files)
            parts.append(f"All periods, with their releases and sources, are in {links}.")
    return "\n\n".join(parts) + "\n"


def _markdown_item(brief: BriefDetail, item: BriefItem, chart_files: list[str]) -> list[str]:
    if item.kind == "table":
        return _markdown_table(brief.tables[item.index])
    alt = str(brief.charts[item.index]["description"]).replace("[", "(").replace("]", ")")
    return [f"![{alt}]({chart_files[item.index]})"]


def _markdown_table(table: CombinedTable) -> list[str]:
    heads = [f"{c.label} ({c.unit})" for c in table.columns]
    rows = [f"| Period | {' | '.join(heads)} |", "|---|" + "---:|" * len(heads)]
    for r in table.rows:
        rows.append(f"| {r.period_label} | {' | '.join(v or 'No value' for v in r.values)} |")
    out = ["\n".join(rows)]
    if len(table.rows) < table.total_periods:
        out.append(
            f"The table shows the latest {len(table.rows)} of {table.total_periods} periods."
        )
    return out


def export_brief(session: Session, brief_id: str) -> BriefExport:
    """A zip of the Markdown file, its charts as PNG and SVG, and each series as CSV (BRIEF-4)."""
    record = _load(session, brief_id)
    brief = _detail(session, record)
    slug = re.sub(r"[^a-z0-9]+", "-", brief.title.lower()).strip("-")[:60] or "brief"
    parts = brief_parts.parts_of(_snapshot(record))
    one_chart, one_series = len(brief.charts) == 1, len(parts) == 1
    chart_names = ["chart" if one_chart else f"chart-{i + 1}" for i in range(len(brief.charts))]
    csv_names = [
        "data.csv" if one_series else f"data-{i}-{p.data.series.id}.csv"
        for i, p in enumerate(parts, start=1)
    ]
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("brief.md", to_markdown(brief, [f"{n}.png" for n in chart_names], csv_names))
        for name, chart in zip(chart_names, brief.charts, strict=True):
            for fmt in ChartFormat:
                z.writestr(f"{name}.{fmt}", render_chart(chart, fmt))
        for csv_name, p in zip(csv_names, parts, strict=True):
            z.writestr(csv_name, csv_export(p.data).text)
    return BriefExport(filename=f"econbrief_{slug}.zip", content=out.getvalue())
