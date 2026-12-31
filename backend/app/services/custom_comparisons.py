"""Comparisons of series the user chooses (Spec.md COMP-5).

The series must have the same type and seasonal adjustment. The result has the same shape
as a predefined comparison, and every view also passes `comparisons.check_view`.
"""

from datetime import date

from sqlalchemy.orm import Session

from app.models import Series
from app.schemas.comparisons import ComparisonDetail, ComparisonObservations
from app.services.catalogue import NotFoundError
from app.services.comparisons import SeriesFacts, build_observations, build_view, check_view
from app.services.comparisons_data import MemberDef, ViewDef, short_label
from app.services.series import check_range
from app.services.series_types import TYPE_LABELS, SeriesType, price_basis, series_type
from app.services.transforms import Transformation

MIN_SERIES = 2

CONTEXT_NOTE = (
    "Series that move together, or one after the other, do not show that one causes the other."
)


PRICE_BASIS_NOTE = (
    "These series are valued at different prices: some with the effect of price changes "
    "removed, and some at the prices of the time. Their levels cannot be compared, so only "
    "annual % change is shown."
)


class IncompatibleSelectionError(ValueError):
    """Raised when the chosen series cannot be compared. The message is shown to the user."""


def _load(session: Session, series_ids: list[str]) -> list[Series]:
    if len(series_ids) < MIN_SERIES:
        raise IncompatibleSelectionError(f"Choose at least {MIN_SERIES} series to compare.")
    if len(set(series_ids)) < len(series_ids):
        raise IncompatibleSelectionError("Each series can be chosen only once.")
    out = []
    for series_id in series_ids:
        series = session.get(Series, series_id)
        if series is None:
            raise NotFoundError(f"No series with ID {series_id!r}")
        out.append(series)
    return out


def _check_compatible(chosen: list[Series]) -> SeriesType:
    types = list(dict.fromkeys(series_type(s.unit, s.measure) for s in chosen))
    if len(types) > 1:
        names = ", ".join(TYPE_LABELS[t] for t in types)
        raise IncompatibleSelectionError(
            f"These series are of different types ({names}). Choose series of one type."
        )
    adjustments = list(dict.fromkeys(s.seasonal_adjustment for s in chosen))
    if len(adjustments) > 1:
        raise IncompatibleSelectionError(
            f"These series mix seasonal adjustments ({', '.join(adjustments)}). "
            "Choose series with the same adjustment."
        )
    return types[0]


def _mixes_price_bases(chosen: list[Series]) -> bool:
    return len({price_basis(s.unit, s.measure) for s in chosen} - {None}) > 1


def context_note(session: Session, series_ids: list[str]) -> str:
    """The fixed warning against causal reading, and why a view is missing if one is."""
    if _mixes_price_bases(_load(session, series_ids)):
        return f"{PRICE_BASIS_NOTE} {CONTEXT_NOTE}"
    return CONTEXT_NOTE


def _views(chosen: list[Series], kind: SeriesType) -> list[ViewDef]:
    """The published values if they share a unit and price basis, then annual % change if
    it is offered."""

    def view(view_id: str, label: str, transformation: Transformation) -> ViewDef:
        members = tuple(MemberDef(s.id, short_label(s.id, s.name), transformation) for s in chosen)
        return ViewDef(view_id, label, members)

    views = []
    if len({s.unit for s in chosen}) == 1 and not _mixes_price_bases(chosen):
        views.append(view("published", "As published", Transformation.LEVEL))
    if kind in (SeriesType.INDEX, SeriesType.LEVEL):
        views.append(view("annual-change", "Annual % change", Transformation.YEAR_EARLIER))
    catalogue = {s.id: SeriesFacts(s.unit, s.seasonal_adjustment, s.measure) for s in chosen}
    for v in views:
        check_view(v, catalogue)
    return views


def _define(session: Session, series_ids: list[str]) -> tuple[SeriesType, list[ViewDef]]:
    chosen = _load(session, series_ids)
    kind = _check_compatible(chosen)
    return kind, _views(chosen, kind)


def _name(kind: SeriesType, view: ViewDef) -> str:
    """'A vs B' for two series; for more, what is shown and how many (names would not fit)."""
    if len(view.members) == 2:
        return " vs ".join(m.label for m in view.members)
    changed = view.members[0].transformation is not Transformation.LEVEL
    shown = view.label if changed else TYPE_LABELS[kind]
    return f"{shown}: {len(view.members)} series compared"


def get_comparison(session: Session, series_ids: list[str]) -> ComparisonDetail:
    kind, views = _define(session, series_ids)
    return ComparisonDetail(
        id="custom",
        name=_name(kind, views[0]),
        views=[build_view(session, v) for v in views],
        context_note=context_note(session, series_ids),
        references=[],
        awaiting_review=False,
    )


def find_view(session: Session, series_ids: list[str], view_id: str | None) -> ViewDef:
    """A view of the chosen series; the default one if no ID is given."""
    _, views = _define(session, series_ids)
    view = next((v for v in views if v.id == view_id), None) if view_id else views[0]
    if view is None:
        raise NotFoundError(f"This comparison has no view {view_id!r}")
    return view


def get_observations(
    session: Session,
    series_ids: list[str],
    view_id: str | None = None,
    start: date | None = None,
    end: date | None = None,
) -> ComparisonObservations:
    """Each chosen series' values in [start, end] at its own frequency, with a chart."""
    check_range(start, end)
    kind, _ = _define(session, series_ids)
    view = find_view(session, series_ids, view_id)
    return build_observations(session, "custom", _name(kind, view), view, start, end)
