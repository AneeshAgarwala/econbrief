"""Predefined comparisons: rule checks, lookup by indicator, and data (Spec.md COMP-1 to 3).

Each series keeps its own frequency: nothing is resampled or aligned (COMP-2).
"""

from datetime import date
from typing import NamedTuple

from sqlalchemy.orm import Session

from app.models import Series
from app.schemas.comparisons import (
    ComparisonDetail,
    ComparisonMember,
    ComparisonObservations,
    ComparisonSummary,
    ComparisonView,
    MemberObservations,
    TableColumn,
)
from app.services.catalogue import FREQUENCY_NAMES, NotFoundError, build_series_info
from app.services.charts import comparison_charts
from app.services.comparisons_data import COMPARISONS, Axes, ComparisonDef, ViewDef
from app.services.guidance import build_references
from app.services.series import check_range, load_series, transformed_rows, view_text
from app.services.series_types import price_basis
from app.services.tables import combined_tables
from app.services.transforms import Transformation, available

PERCENT_UNITS = frozenset({"%", "% p.a."})

DUAL_AXIS_WARNING = (
    "These series use different units, so each has its own axis. Where the lines cross and "
    "how far apart they are depend only on how the axes are scaled. To compare how they "
    "move, use the annual % change view."
)


class InvalidComparisonError(ValueError):
    """Raised when a comparison definition breaks a rule in check_view."""


def shown_unit(unit: str, transformation: Transformation) -> str:
    return unit if transformation is Transformation.LEVEL else "%"


class SeriesFacts(NamedTuple):
    """What the comparison rules need to know about a series."""

    unit: str
    seasonal_adjustment: str
    measure: str


def check_view(view: ViewDef, series: dict[str, SeriesFacts]) -> None:
    """Check a view against the comparison rules (PLAN.md D4, Spec.md COMP-3)."""
    if len(view.members) < 2:
        raise InvalidComparisonError(f"{view.id}: a comparison needs at least two series.")
    missing = [m.series_id for m in view.members if m.series_id not in series]
    if missing:
        raise InvalidComparisonError(f"{view.id}: unknown series {missing}.")
    if len({series[m.series_id].seasonal_adjustment for m in view.members}) > 1:
        raise InvalidComparisonError(f"{view.id}: series mix seasonal adjustments.")
    for m in view.members:
        if m.transformation not in available(series[m.series_id].unit):
            raise InvalidComparisonError(f"{view.id}: {m.series_id} has no {m.transformation}.")
    units = {shown_unit(series[m.series_id].unit, m.transformation) for m in view.members}
    if view.axes is Axes.SHARED and len(units) > 1 and not units <= PERCENT_UNITS:
        raise InvalidComparisonError(
            f"{view.id}: units {sorted(units)} cannot share an axis. Convert them to % change "
            "or use two axes."
        )
    bases = {
        price_basis(series[m.series_id].unit, series[m.series_id].measure)
        for m in view.members
        if m.transformation is Transformation.LEVEL
    }
    if view.axes is Axes.SHARED and len(bases - {None}) > 1:
        raise InvalidComparisonError(
            f"{view.id}: levels at constant and current prices cannot share an axis."
        )
    if view.axes is Axes.DUAL and (len(view.members) != 2 or len(units) == 1):
        raise InvalidComparisonError(
            f"{view.id}: two axes are only for two series in different units."
        )


def _find(comparison_id: str) -> ComparisonDef:
    for c in COMPARISONS:
        if c.id == comparison_id:
            return c
    raise NotFoundError(f"No comparison with ID {comparison_id!r}")


def _series(session: Session, series_id: str) -> Series:
    series = session.get(Series, series_id)
    if series is None:  # pragma: no cover - guarded by the definition tests
        raise NotFoundError(f"No series with ID {series_id!r}")
    return series


def for_indicator(session: Session, indicator_id: str) -> list[ComparisonSummary]:
    """The comparisons with a series of this indicator in any view (COMP-1)."""
    out = []
    for c in COMPARISONS:
        ids = {m.series_id for v in c.views for m in v.members}
        if any(_series(session, sid).indicator_id == indicator_id for sid in ids):
            out.append(
                ComparisonSummary(
                    id=c.id, name=c.name, labels=[m.label for m in c.views[0].members]
                )
            )
    return out


def list_comparisons() -> list[ComparisonSummary]:
    return [
        ComparisonSummary(id=c.id, name=c.name, labels=[m.label for m in c.views[0].members])
        for c in COMPARISONS
    ]


def build_view(session: Session, view: ViewDef) -> ComparisonView:
    members = []
    firsts: list[date] = []
    lasts: list[date] = []
    frequencies = []
    for m in view.members:
        series, indicator, source = load_series(session, m.series_id)
        info = build_series_info(session, series, source)
        option, text, note = view_text(series, info, m.transformation)
        members.append(
            ComparisonMember(
                label=m.label,
                indicator_id=indicator.id,
                indicator_name=indicator.name,
                series=info,
                transformation=option,
                unit=text.unit,
                subtitle=text.subtitle,
                note=note,
            )
        )
        values = [
            r.period_start
            for r in transformed_rows(session, series, m.transformation, None, None)
            if r.value is not None
        ]
        if values:
            firsts.append(values[0])
            lasts.append(values[-1])
        frequencies.append((m.label, series.frequency))
    frequency_note = None
    if len({f for _, f in frequencies}) > 1:
        each = "; ".join(f"{label} {FREQUENCY_NAMES.get(f, f)}" for label, f in frequencies)
        frequency_note = (
            f"Each series is shown at its own frequency ({each}). Nothing is resampled."
        )
    return ComparisonView(
        id=view.id,
        label=view.label,
        axes=view.axes,
        members=members,
        shared_start=max(firsts) if len(firsts) == len(view.members) else None,
        latest=max(lasts) if lasts else None,
        warning=DUAL_AXIS_WARNING if view.axes is Axes.DUAL else None,
        frequency_note=frequency_note,
    )


def get_comparison(session: Session, comparison_id: str) -> ComparisonDetail:
    c = _find(comparison_id)
    return ComparisonDetail(
        id=c.id,
        name=c.name,
        views=[build_view(session, v) for v in c.views],
        context_note=c.context_note,
        references=build_references(c.references),
        awaiting_review=c.reviewed_on is None,
    )


def find_view(comparison_id: str, view_id: str | None) -> ViewDef:
    """A view of a predefined comparison; the default one if no ID is given."""
    c = _find(comparison_id)
    view = next((v for v in c.views if v.id == view_id), None) if view_id else c.views[0]
    if view is None:
        raise NotFoundError(f"{c.name} has no view {view_id!r}")
    return view


def get_observations(
    session: Session,
    comparison_id: str,
    view_id: str | None = None,
    start: date | None = None,
    end: date | None = None,
) -> ComparisonObservations:
    """Each series' values in [start, end] at its own frequency, with a chart."""
    check_range(start, end)
    name = _find(comparison_id).name
    view_def = find_view(comparison_id, view_id)
    return build_observations(session, comparison_id, name, view_def, start, end)


def build_observations(
    session: Session,
    comparison_id: str,
    name: str,
    view_def: ViewDef,
    start: date | None,
    end: date | None,
) -> ComparisonObservations:
    view = build_view(session, view_def)
    members = [
        MemberObservations(
            label=m.label,
            series_id=m.series_id,
            observations=transformed_rows(
                session, _series(session, m.series_id), m.transformation, start, end
            ),
        )
        for m in view_def.members
    ]
    return ComparisonObservations(
        id=comparison_id,
        name=name,
        view=view,
        start=start,
        end=end,
        members=members,
        charts=comparison_charts(name, view, members),
        tables=combined_tables(
            [
                (
                    TableColumn(label=m.label, unit=m.unit, subtitle=m.subtitle),
                    m.series.frequency,
                    rows.observations,
                )
                for m, rows in zip(view.members, members, strict=True)
            ]
        ),
    )
