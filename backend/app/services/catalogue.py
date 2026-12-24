"""Reading the catalogue for the API: themes, indicators, series and search."""

from datetime import UTC, date, datetime
from decimal import ROUND_HALF_UP, Decimal

from sqlalchemy import Select, func, select
from sqlalchemy.orm import Session, selectinload

from app.models import Indicator, Series, Source, Theme
from app.schemas.catalogue import (
    IndicatorDetail,
    IndicatorSummary,
    LatestValue,
    SearchResults,
    SeriesInfo,
    SeriesOption,
    SourceInfo,
    ThemeDetail,
    ThemeSummary,
    TransformationOption,
)
from app.services.catalogue_data import ABS, all_series
from app.services.comparisons_data import short_label
from app.services.ingest import abs as abs_source
from app.services.ingest import rba as rba_source
from app.services.observations import latest_release, latest_with_precision
from app.services.series_types import TYPE_LABELS, series_type
from app.services.transforms import available, label

_MONTHS = (
    "January",
    "February",
    "March",
    "April",
    "May",
    "June",
    "July",
    "August",
    "September",
    "October",
    "November",
    "December",
)

FREQUENCY_NAMES = {"M": "monthly", "Q": "quarterly"}

# Position of each series in the catalogue definitions, for a stable display order.
_SERIES_ORDER = {s.id: i for i, (_, s) in enumerate(all_series())}


class NotFoundError(LookupError):
    """Raised when a requested theme, indicator or series does not exist."""


def period_label(period_start: date, frequency: str) -> str:
    """Label a period following ABS conventions (Brand.md §3.2).

    'November 2026' for a month, 'September quarter 2026' for a quarter.
    """
    if frequency == "Q":
        end_month = period_start.month + 2
        return f"{_MONTHS[end_month - 1]} quarter {period_start.year}"
    return f"{_MONTHS[period_start.month - 1]} {period_start.year}"


def display_value(value: Decimal, decimals: int | None) -> str:
    """Round to the published number of decimal places, never adding precision."""
    if decimals is None:
        return str(value)
    return str(value.quantize(Decimal(1).scaleb(-decimals), rounding=ROUND_HALF_UP))


def as_utc(moment: datetime) -> datetime:
    """Stored timestamps are UTC, but SQLite returns them without a timezone."""
    return moment if moment.tzinfo else moment.replace(tzinfo=UTC)


def source_url(series: Series) -> str:
    """The data file EconBrief retrieves the series from."""
    if series.source_id == ABS:
        return abs_source.series_url(series.source_dataset, series.source_key)
    return rba_source.table_url(series.source_dataset)


def _ordered(series: list[Series]) -> list[Series]:
    """Default series first, then catalogue order."""
    return sorted(series, key=lambda s: (not s.is_default, _SERIES_ORDER.get(s.id, 10_000)))


def _latest(session: Session, series: Series) -> LatestValue | None:
    obs = latest_with_precision(session, series.id)
    if obs is None:
        return None
    return LatestValue(
        series_id=series.id,
        period_start=obs.period_start,
        period_label=period_label(obs.period_start, series.frequency),
        value=str(obs.value),
        display_value=display_value(obs.value, obs.decimals),
        decimals=obs.decimals,
        unit=series.unit,
        measure=series.measure,
        frequency=series.frequency,
        seasonal_adjustment=series.seasonal_adjustment,
    )


def _summary(session: Session, indicator: Indicator) -> IndicatorSummary:
    ordered = _ordered(indicator.series)
    return IndicatorSummary(
        id=indicator.id,
        name=indicator.name,
        theme_id=indicator.theme_id,
        theme_name=indicator.theme.name,
        latest=_latest(session, ordered[0]) if ordered else None,
    )


def _indicators_query() -> Select[Indicator]:
    return (
        select(Indicator)
        .options(selectinload(Indicator.series), selectinload(Indicator.theme))
        .order_by(Indicator.sort_order)
    )


def list_themes(session: Session) -> list[ThemeSummary]:
    counts = (
        select(Indicator.theme_id, func.count(Indicator.id).label("n"))
        .group_by(Indicator.theme_id)
        .subquery()
    )
    rows = session.execute(
        select(Theme, func.coalesce(counts.c.n, 0))
        .outerjoin(counts, counts.c.theme_id == Theme.id)
        .order_by(Theme.sort_order)
    )
    return [ThemeSummary(id=t.id, name=t.name, indicator_count=n) for t, n in rows]


def get_theme(session: Session, theme_id: str) -> ThemeDetail:
    theme = session.get(Theme, theme_id)
    if theme is None:
        raise NotFoundError(f"No theme with ID {theme_id!r}")
    indicators = session.scalars(_indicators_query().where(Indicator.theme_id == theme_id))
    return ThemeDetail(
        id=theme.id,
        name=theme.name,
        indicators=[_summary(session, ind) for ind in indicators],
    )


def get_indicator(session: Session, indicator_id: str) -> IndicatorDetail:
    indicator = session.scalars(_indicators_query().where(Indicator.id == indicator_id)).first()
    if indicator is None:
        raise NotFoundError(f"No indicator with ID {indicator_id!r}")
    sources = {s.id: s for s in session.scalars(select(Source))}
    series_info = [
        build_series_info(session, s, sources[s.source_id]) for s in _ordered(indicator.series)
    ]
    return IndicatorDetail(
        id=indicator.id,
        name=indicator.name,
        description=indicator.description,
        theme_id=indicator.theme_id,
        theme_name=indicator.theme.name,
        series=series_info,
    )


def list_series(session: Session) -> list[SeriesOption]:
    """Every series in catalogue order, with its type (Spec.md COMP-5)."""
    out = []
    for indicator in session.scalars(_indicators_query()):
        for s in _ordered(indicator.series):
            kind = series_type(s.unit, s.measure)
            out.append(
                SeriesOption(
                    id=s.id,
                    name=s.name,
                    label=short_label(s.id, s.name),
                    indicator_id=indicator.id,
                    indicator_name=indicator.name,
                    theme_id=indicator.theme_id,
                    theme_name=indicator.theme.name,
                    type=kind,
                    type_label=TYPE_LABELS[kind],
                    unit=s.unit,
                    frequency=s.frequency,
                    seasonal_adjustment=s.seasonal_adjustment,
                    subtitle=series_subtitle(s),
                )
            )
    return out


def series_subtitle(series: Series) -> str:
    """Measure, unit, adjustment and frequency, e.g. 'Rate, %, seasonally adjusted, monthly'."""
    frequency = FREQUENCY_NAMES.get(series.frequency, series.frequency)
    adjustment = series.seasonal_adjustment.lower()
    return f"{series.measure}, {series.unit}, {adjustment}, {frequency}"


def short_date(day: date) -> str:
    """'17 Dec 2026'."""
    return f"{day.day} {day:%b %Y}"


def source_line(series: Series, retrieved_at: datetime | None) -> str:
    """The citation shown under every figure (Brand.md §3.4)."""
    retrieved = f", retrieved {short_date(as_utc(retrieved_at).date())}" if retrieved_at else ""
    return f"Source: {series.source_id}, {series.name} (series {series.source_key}){retrieved}."


def build_series_info(session: Session, s: Series, src: Source) -> SeriesInfo:
    release = latest_release(session, s.id)
    retrieved_at = as_utc(release.retrieved_at) if release else None
    return SeriesInfo(
        id=s.id,
        name=s.name,
        measure=s.measure,
        unit=s.unit,
        unit_multiplier=s.unit_multiplier,
        frequency=s.frequency,
        seasonal_adjustment=s.seasonal_adjustment,
        is_default=s.is_default,
        subtitle=series_subtitle(s),
        source=SourceInfo(
            id=src.id, name=src.name, licence=src.licence, attribution=src.attribution
        ),
        source_dataset=s.source_dataset,
        source_key=s.source_key,
        source_url=source_url(s),
        source_line=source_line(s, retrieved_at),
        latest=_latest(session, s),
        last_retrieved_at=retrieved_at,
        source_published=release.source_published if release else None,
        release_tag=release.release_tag if release else None,
        transformations=[
            TransformationOption(id=t, label=label(t, s.frequency)) for t in available(s.unit)
        ],
    )


def _search_score(indicator: Indicator, terms: list[str], phrase: str) -> int:
    """0 if any term is missing; otherwise higher for matches in more prominent fields."""
    name = indicator.name.lower()
    keywords = [k.strip().lower() for k in indicator.keywords.split(",") if k.strip()]
    haystack = " ".join(
        [name, indicator.description.lower(), indicator.theme.name.lower(), *keywords]
    )
    if not all(term in haystack for term in terms):
        return 0
    if phrase in name:
        return 3
    if phrase in keywords:
        return 2
    return 1


def search_indicators(session: Session, query: str) -> SearchResults:
    """Match indicators whose name, description, theme or keywords contain every term."""
    phrase = " ".join(query.lower().split())
    terms = phrase.split()
    if not terms:
        return SearchResults(query=query, results=[])
    scored = []
    for indicator in session.scalars(_indicators_query()):
        score = _search_score(indicator, terms, phrase)
        if score:
            scored.append((-score, indicator.sort_order, indicator))
    scored.sort(key=lambda item: (item[0], item[1]))
    return SearchResults(query=query, results=[_summary(session, ind) for *_, ind in scored])
