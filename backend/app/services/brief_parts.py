"""Putting the series of a brief together: names, charts, tables and generated text.

Everything here is worked out from the saved figures, so it needs no database.
"""

import re
from datetime import date
from typing import Any

from app.schemas.briefs import BriefItem, BriefPart, BriefSnapshot, ItemPosition, SectionId
from app.schemas.comparisons import (
    CombinedTable,
    ComparisonMember,
    ComparisonView,
    MemberObservations,
    TableColumn,
)
from app.services.catalogue import FREQUENCY_NAMES
from app.services.charts import comparison_charts
from app.services.comparisons import DUAL_AXIS_WARNING
from app.services.comparisons_data import Axes, short_label
from app.services.custom_comparisons import CONTEXT_NOTE
from app.services.shown_kind import shown_kind
from app.services.tables import combined_tables
from app.services.transforms import Transformation

CHANGE_NAMES = {
    Transformation.YEAR_EARLIER: "annual % change",
    Transformation.PREVIOUS_PERIOD: "% change on previous period",
}


def parts_of(snapshot: BriefSnapshot) -> list[BriefPart]:
    return [snapshot, *snapshot.added]


def snapshot_of(parts: list[BriefPart], two_axes: bool = False) -> BriefSnapshot:
    first, *added = parts
    fields = {name: getattr(first, name) for name in BriefPart.model_fields}
    # Two axes are only for the two series they were made for.
    pair = sum(p.chart == 0 for p in parts) == 2
    return BriefSnapshot(
        **fields,
        added=[BriefPart(**{n: getattr(p, n) for n in BriefPart.model_fields}) for p in added],
        two_axes=two_axes and pair,
    )


def key(part: BriefPart) -> tuple[str, Transformation]:
    return part.data.series.id, part.data.transformation.id


def labels(parts: list[BriefPart]) -> list[str]:
    """A different short name for each series, e.g. 'Unemployment rate (trend)'."""
    names = [p.label or short_label(p.data.series.id, p.data.series.name) for p in parts]
    out = list(names)
    for name in {n for n in names if names.count(n) > 1}:
        same = [i for i, n in enumerate(names) if n == name]
        # The first of these that tells every one of them apart.
        options = [
            [CHANGE_NAMES.get(parts[i].data.transformation.id, "level") for i in same],
            [parts[i].data.series.seasonal_adjustment.lower() for i in same],
            [FREQUENCY_NAMES.get(parts[i].data.series.frequency, "") for i in same],
            [parts[i].data.series.measure.lower() for i in same],
            [parts[i].data.subtitle for i in same],
        ]
        chosen = next(o for o in options if len(set(o)) == len(same) or o is options[-1])
        for i, detail in zip(same, chosen, strict=True):
            out[i] = f"{name} ({detail})"
    return out


def title(parts: list[BriefPart]) -> str:
    """The title a brief starts with: what it covers and up to when."""
    if len(parts) == 1:
        data = parts[0].data
        return f"{data.indicator_name}: {data.observations[-1].period_label}"
    names = labels(parts)
    last = max((p.data.observations[-1] for p in parts), key=lambda r: r.period_start)
    shown = _listed(names) if len(names) <= 3 else f"{names[0]} and {len(names) - 1} other series"
    return f"{shown[:160]}: {last.period_label}"


def _listed(names: list[str]) -> str:
    return names[0] if len(names) == 1 else f"{', '.join(names[:-1])} and {names[-1]}"


def chart_for(part: BriefPart, parts: list[BriefPart], two_axes: bool) -> int:
    """The chart a new series joins: one that shows the same kind of values, or a new one."""
    for other in parts:
        if shown_kind(other.data) == shown_kind(part.data) and not (two_axes and other.chart == 0):
            return other.chart
    return max((p.chart for p in parts), default=-1) + 1


def charts(snapshot: BriefSnapshot) -> dict[str, dict[str, Any]]:
    """Each chart by its ID, which stays the same while any of its series are in the brief."""
    parts = parts_of(snapshot)
    named = list(zip(labels(parts), parts, strict=True))
    out: dict[str, dict[str, Any]] = {}
    for number in dict.fromkeys(p.chart for p in parts):
        members = [(label, p) for label, p in named if p.chart == number]
        if len(members) == 1:
            out[f"chart-{number}"] = members[0][1].data.chart
            continue
        axes = Axes.DUAL if snapshot.two_axes and number == 0 else Axes.SHARED
        names = [label for label, _ in members]
        heading = " vs ".join(names) if len(names) == 2 else f"{len(names)} series compared"
        split = comparison_charts(
            heading,
            _view(members, axes),
            [
                MemberObservations(
                    label=label, series_id=p.data.series.id, observations=p.data.observations
                )
                for label, p in members
            ],
        )
        for n, chart in enumerate(split, start=1):
            out[f"chart-{number}" if n == 1 else f"chart-{number}-{n}"] = chart
    return out


def _view(members: list[tuple[str, BriefPart]], axes: Axes) -> ComparisonView:
    return ComparisonView(
        id="brief",
        label="",
        axes=axes,
        members=[
            ComparisonMember(
                label=label,
                indicator_id=p.data.indicator_id,
                indicator_name=p.data.indicator_name,
                series=p.data.series,
                transformation=p.data.transformation,
                unit=p.data.unit,
                subtitle=p.data.subtitle,
                note=p.data.note,
            )
            for label, p in members
        ],
        shared_start=None,
        latest=None,
        warning=DUAL_AXIS_WARNING if axes is Axes.DUAL else None,
        frequency_note=None,
    )


def tables(parts: list[BriefPart], limit: int) -> list[CombinedTable]:
    return combined_tables(
        [
            (
                TableColumn(label=label, unit=p.data.unit, subtitle=p.data.subtitle),
                p.data.series.frequency,
                p.data.observations,
            )
            for label, p in zip(labels(parts), parts, strict=True)
        ],
        limit,
    )


def items(snapshot: BriefSnapshot) -> list[BriefItem]:
    """Every chart and table with its position: those moved first, then the rest."""
    parts = parts_of(snapshot)
    ids = [("chart", i, name) for i, name in enumerate(charts(snapshot))]
    frequencies = dict.fromkeys(p.data.series.frequency for p in parts)  # as in tables()
    ids += [("table", i, f"table-{f}") for i, f in enumerate(frequencies)]
    unmoved = {
        name: BriefItem.model_validate(
            {"item": name, "section": SectionId.TREND, "kind": kind, "index": i}
        )
        for kind, i, name in ids
    }
    moved = [
        unmoved.pop(p.item).model_copy(update={"section": p.section, "paragraph": p.paragraph})
        for p in snapshot.layout
        if p.item in unmoved
    ]
    return [*moved, *unmoved.values()]


def with_layout(snapshot: BriefSnapshot, layout: list[ItemPosition]) -> BriefSnapshot:
    """Set the layout, without charts and tables that are not in the brief."""
    known = {i.item for i in items(snapshot)}
    return snapshot.model_copy(update={"layout": [p for p in layout if p.item in known]})


def place(text: str, positions: list[BriefItem]) -> list[str | BriefItem]:
    """A section's text and its charts and tables, in reading order.

    The brief page does the same (frontend/src/lib/brief-layout.ts), so keep them in step.
    """
    text = text.strip()
    paragraphs = re.split(r"\n(?:[ \t]*\n)+", text) if text else []
    end = len(paragraphs)

    def slot(item: BriefItem) -> int:
        return end if item.paragraph is None else min(item.paragraph, end)

    if all(slot(i) == end for i in positions):  # leave the text exactly as it was written
        return [*([text] if text else []), *positions]
    out: list[str | BriefItem] = []
    for n in range(end + 1):
        out += [i for i in positions if slot(i) == n]
        out += paragraphs[n : n + 1]
    return out


def generated_text(parts: list[BriefPart]) -> dict[SectionId, str]:
    """The filled-in sections. With several series, each has its own passage under its name."""
    if len(parts) == 1:
        return parts[0].generated
    names = labels(parts)
    out: dict[SectionId, str] = {}
    for section in parts[0].generated:
        texts = [p.generated.get(section, "") for p in parts]
        if section is SectionId.SOURCES:
            out[section] = _sources(texts)
            continue
        out[section] = "\n\n".join(_passages(names, texts))
        if section is SectionId.CONTEXT:
            out[section] += f"\n\nReading these series together:\n\n{CONTEXT_NOTE}"
    return out


# Said once for each series, even if the words are the same.
_REPEATED = ("EconBrief has not", "Known breaks", "This list", "- ")


def _passages(names: list[str], texts: list[str]) -> list[str]:
    seen: set[str] = set()
    out = []
    for name, text in zip(names, texts, strict=True):
        out.append(f"{name}:")
        for paragraph in text.split("\n\n"):
            # Two series of one indicator share its definition and context.
            if paragraph in seen and not paragraph.startswith(_REPEATED):
                continue
            seen.add(paragraph)
            out.append(paragraph)
    return out


def _sources(texts: list[str]) -> str:
    """One list of data sources and one of references, each entry once."""
    data: dict[str, None] = {}
    references: dict[str, None] = {}
    licences: dict[str, None] = {}
    for text in texts:
        current = licences
        for paragraph in text.split("\n\n"):
            if paragraph == "Data:":
                current = data
            elif paragraph == "Methodology and context:":
                current = references
            elif paragraph.startswith("- "):
                current.update(dict.fromkeys(paragraph.split("\n")))
            else:
                licences[paragraph] = None
    return "\n\n".join(
        [
            "Data:",
            "\n".join(data),
            "Methodology and context:",
            "\n".join(references),
            *licences,
        ]
    )


def brief_range(parts: list[BriefPart]) -> tuple[date | None, date | None]:
    return parts[0].data.start, parts[0].data.end
