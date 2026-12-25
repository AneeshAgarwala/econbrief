"""Creating, editing and exporting indicator briefs (Spec.md BRIEF-1 to BRIEF-6)."""

import io
import json
import logging
import re
import zipfile
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Brief, Indicator, LlmDraft
from app.schemas.briefs import (
    AiDraftInfo,
    BriefCreate,
    BriefDetail,
    BriefSection,
    BriefSnapshot,
    BriefSummary,
    BriefUpdate,
    SectionId,
)
from app.schemas.catalogue import ObservationRow, SeriesObservations
from app.services.brief_text import generated_sections
from app.services.catalogue import NotFoundError, as_utc, short_date
from app.services.catalogue_data import label_frequency
from app.services.chart_export import ChartFormat, render_chart
from app.services.charts import with_unit
from app.services.guidance import build_guidance
from app.services.llm.drafting import CheckedDraft
from app.services.series import csv_export, get_observations, load_series, transformed_rows

TABLE_PERIODS = 12

logger = logging.getLogger(__name__)

Drafter = Callable[[SeriesObservations], CheckedDraft]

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


class NothingPassedError(RuntimeError):
    """Raised when no sentence of a draft could be checked against the data."""


@dataclass(frozen=True)
class BriefExport:
    filename: str
    content: bytes


def create_brief(session: Session, request: BriefCreate) -> BriefDetail:
    """Fill in the template from the view shown, and save it."""
    data = get_observations(
        session, request.series_id, request.start, request.end, request.transform
    )
    if not any(r.value is not None for r in data.observations):
        raise EmptyBriefError("There are no observations in this range. Choose a wider range.")
    series, indicator, _ = load_series(session, request.series_id)
    guidance = build_guidance(
        indicator.id, {s.id: label_frequency(s.id, s.frequency) for s in indicator.series}
    )
    history = transformed_rows(session, series, request.transform, None, request.end)
    snapshot = BriefSnapshot(
        data=data,
        generated=generated_sections(data, history, guidance),
        guidance_awaiting_review=guidance.awaiting_review,
    )
    last = data.observations[-1].period_label
    now = datetime.now(UTC)
    brief = Brief(
        id=uuid4().hex,
        indicator_id=indicator.id,
        title=f"{indicator.name}: {last}",
        created_at=now,
        updated_at=now,
        snapshot=snapshot.model_dump_json(),
        texts="{}",
    )
    session.add(brief)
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
    """Save the user's text. Generated text that is sent back unchanged is not stored."""
    brief = _load(session, brief_id)
    generated = _snapshot(brief).generated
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


def delete_brief(session: Session, brief_id: str) -> None:
    session.delete(_load(session, brief_id))
    session.commit()


def draft_facts(session: Session, brief_id: str, drafter: Drafter) -> BriefDetail:
    """Draft "What the data shows" from the brief's own figures (Spec.md AI-1 to AI-5).

    Only sentences that passed the checker are put in the brief. Every draft is recorded.
    """
    brief = _load(session, brief_id)
    _check_free(session, brief)
    data = _snapshot(brief).data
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
    texts = _texts(brief)
    ai_draft = _ai_draft(_current_draft(session, brief))
    sections = []
    for section, title in SECTION_TITLES.items():
        generated = snapshot.generated.get(section)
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
        data=snapshot.data,
        table=snapshot.data.observations[: -TABLE_PERIODS - 1 : -1],
        guidance_awaiting_review=snapshot.guidance_awaiting_review,
        data_changed=_data_changed(session, snapshot.data),
    )


def _data_changed(session: Session, data: SeriesObservations) -> bool:
    """Whether the brief's view would now show other figures: new periods or revisions."""
    series, _, _ = load_series(session, data.series.id)
    now = transformed_rows(session, series, data.transformation.id, data.start, data.end)

    def figures(rows: list[ObservationRow]) -> list[tuple[object, ...]]:
        return [(r.period_start, r.value) for r in rows]

    return figures(now) != figures(data.observations)


def to_markdown(brief: BriefDetail, chart_file: str, csv_file: str) -> str:
    """The brief as Markdown, with every section, the chart, its table and references."""
    data = brief.data
    parts = [
        f"# {brief.title}",
        f"*Created with EconBrief on {short_date(brief.created_at.date())}. Figures are as "
        "retrieved then, and may since have been revised.*",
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
        parts.append(section.text.strip() or "*Not written yet.*")
        if section.id is SectionId.TREND:
            alt = str(data.chart["description"]).replace("[", "(").replace("]", ")")
            parts += [f"![{alt}]({chart_file})", *_markdown_table(brief, csv_file)]
    return "\n\n".join(parts) + "\n"


def _markdown_table(brief: BriefDetail, csv_file: str) -> list[str]:
    data = brief.data
    rows = [f"| Period | {data.series.name} ({data.unit}) |", "|---|---:|"]
    for r in brief.table:
        value = "No value" if r.value is None else with_unit(r.display_value, data.unit)
        rows.append(f"| {r.period_label} | {value} |")
    out = ["\n".join(rows)]
    if len(brief.table) < len(data.observations):
        out.append(
            f"The table shows the latest {len(brief.table)} of {len(data.observations)} periods. "
            f"All of them are in [{csv_file}]({csv_file})."
        )
    out.append(f"*{data.series.source_line}*")
    return out


def export_brief(session: Session, brief_id: str) -> BriefExport:
    """A zip of the Markdown file, the chart as PNG and SVG, and the data as CSV (BRIEF-4)."""
    brief = get_brief(session, brief_id)
    slug = re.sub(r"[^a-z0-9]+", "-", brief.title.lower()).strip("-")[:60] or "brief"
    csv = csv_export(brief.data)
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("brief.md", to_markdown(brief, "chart.png", "data.csv"))
        for fmt in ChartFormat:
            z.writestr(f"chart.{fmt}", render_chart(brief.data.chart, fmt))
        z.writestr("data.csv", csv.text)
    return BriefExport(filename=f"econbrief_{slug}.zip", content=out.getvalue())
