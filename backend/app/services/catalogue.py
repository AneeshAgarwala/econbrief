"""Reading the catalogue for the API: themes, indicators, series and search."""

import re
from datetime import UTC, date, datetime, timedelta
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
from app.services.catalogue_data import (
    ABS,
    KEY_INDICATORS,
    all_series,
    label_frequency,
    published_decimals,
)
from app.services.comparisons_data import short_label
from app.services.guidance import build_guidance
from app.services.ingest import abs as abs_source
from app.services.ingest import rba as rba_source
from app.services.observations import (
    current_observations,
    latest_release,
    latest_with_precision,
)
from app.services.periods import MONTHS_PER_PERIOD, add_months, period_label
from app.services.series_types import TYPE_LABELS, SeriesType, series_type
from app.services.transforms import (
    DISPLAY_DECIMALS,
    UNROUNDED_DECIMALS,
    Transformation,
    available,
    label,
    pct_changes,
    round_to,
)

FREQUENCY_NAMES = {"M": "monthly", "Q": "quarterly"}

# Days after a period ends by which its figures are normally out. Generous, so that a series
# is flagged only when a release has probably been missed.
_RELEASE_DAYS = {"M": 45, "Q": 75}

# Position of each series in the catalogue definitions, for a stable display order.
_SERIES_ORDER = {s.id: i for i, (_, s) in enumerate(all_series())}


class NotFoundError(LookupError):
    """Raised when a requested theme, indicator or series does not exist."""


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
    decimals = published_decimals(series.id, obs.value, obs.decimals)
    return LatestValue(
        series_id=series.id,
        period_start=obs.period_start,
        period_label=period_label(obs.period_start, label_frequency(series.id, series.frequency)),
        value=str(obs.value),
        display_value=display_value(obs.value, decimals),
        decimals=decimals,
        unit=series.unit,
        measure=series.measure,
        frequency=series.frequency,
        seasonal_adjustment=series.seasonal_adjustment,
    )


def _period_end(period_start: date, frequency: str) -> date:
    """The first day after the period."""
    return add_months(period_start, MONTHS_PER_PERIOD[frequency])


def _annual_change(session: Session, series: Series) -> LatestValue | None:
    """The latest % change on a year earlier, calculated from an index or level."""
    latest = latest_with_precision(session, series.id)
    if latest is None:
        return None
    history = current_observations(session, series.id, start=add_months(latest.period_start, -12))
    changes = pct_changes(history, series.frequency, Transformation.YEAR_EARLIER)
    if not changes or changes[-1].value is None:
        return None
    change = changes[-1]
    value = changes[-1].value
    return LatestValue(
        series_id=series.id,
        period_start=change.period_start,
        period_label=period_label(
            change.period_start, label_frequency(series.id, series.frequency)
        ),
        value=str(round_to(value, UNROUNDED_DECIMALS)),
        display_value=display_value(value, DISPLAY_DECIMALS),
        decimals=DISPLAY_DECIMALS,
        unit="%",
        measure=label(Transformation.YEAR_EARLIER, series.frequency),
        frequency=series.frequency,
        seasonal_adjustment=series.seasonal_adjustment,
        calculated=True,
    )


def _also_latest(session: Session, ordered: list[Series]) -> list[LatestValue]:
    """Values that stop the default one being misread as the newest or the whole story."""
    if not ordered:
        return []
    main, *others = ordered
    out: list[LatestValue] = []
    shown = _latest(session, main)
    if shown is not None:
        for s in others:
            if (s.measure, s.seasonal_adjustment) != (main.measure, main.seasonal_adjustment):
                continue
            newer = _latest(session, s)
            if newer and _period_end(newer.period_start, s.frequency) > _period_end(
                shown.period_start, main.frequency
            ):
                out.append(newer)
    kinds = {s.id: series_type(s.unit, s.measure) for s in ordered}
    if SeriesType.ANNUAL_CHANGE not in kinds.values():
        levels = [s for s in ordered if kinds[s.id] in (SeriesType.INDEX, SeriesType.LEVEL)]
        change = _annual_change(session, levels[0]) if levels else None
        if change is not None:
            out.append(change)
    return out


def update_due(latest: date | None, frequency: str, today: date) -> bool:
    """True if the period after `latest` has probably been published by `today`."""
    if latest is None:
        return False
    next_end = _period_end(_period_end(latest, frequency), frequency)
    return today > next_end + timedelta(days=_RELEASE_DAYS[frequency])


def _summary(session: Session, indicator: Indicator) -> IndicatorSummary:
    ordered = _ordered(indicator.series)
    return IndicatorSummary(
        id=indicator.id,
        name=indicator.name,
        theme_id=indicator.theme_id,
        theme_name=indicator.theme.name,
        latest=_latest(session, ordered[0]) if ordered else None,
        also_latest=_also_latest(session, ordered),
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


def key_indicators(session: Session) -> list[IndicatorSummary]:
    """The indicators featured on the home page, in order."""
    found = {
        i.id: i
        for i in session.scalars(_indicators_query().where(Indicator.id.in_(KEY_INDICATORS)))
    }
    return [_summary(session, found[i]) for i in KEY_INDICATORS if i in found]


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
        also_latest=_also_latest(session, _ordered(indicator.series)),
        guidance=build_guidance(
            indicator.id,
            {s.id: label_frequency(s.id, s.frequency) for s in indicator.series},
        ),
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


def citation(series: Series, source: Source, retrieved_at: datetime | None) -> str:
    """A full reference that lets a reader find the same data (Brand.md §3.4)."""
    retrieved = ""
    if retrieved_at:
        retrieved = f"Retrieved {short_date(as_utc(retrieved_at).date())} via EconBrief. "
    return (
        f"{source.name}, {series.name}: {series_subtitle(series)}. "
        f"{series.source_dataset}, series {series.source_key}. "
        f"{retrieved}{source_url(series)}"
    )


def build_series_info(session: Session, s: Series, src: Source) -> SeriesInfo:
    release = latest_release(session, s.id)
    retrieved_at = as_utc(release.retrieved_at) if release else None
    latest = _latest(session, s)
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
        latest=latest,
        last_retrieved_at=retrieved_at,
        last_checked_at=as_utc(s.last_checked_at) if s.last_checked_at else None,
        update_due=update_due(
            latest.period_start if latest else None, s.frequency, datetime.now(UTC).date()
        ),
        citation=citation(s, src, retrieved_at),
        source_published=release.source_published if release else None,
        release_tag=release.release_tag if release else None,
        transformations=[
            TransformationOption(id=t, label=label(t, s.frequency)) for t in available(s.unit)
        ],
    )


def _words(text: str) -> list[str]:
    return re.findall(r"[a-z0-9]+", text.lower())


def _search_score(indicator: Indicator, terms: list[str], phrase: str) -> int:
    """0 if any term is missing; otherwise higher for matches in more prominent fields.

    A term matches the start of a word, so "job" finds "jobs" but "age" does not find "wage".
    """
    name = " ".join(_words(indicator.name))
    keywords = [" ".join(_words(k)) for k in indicator.keywords.split(",")]
    texts = [name, indicator.description, indicator.theme.name, *keywords]
    for s in indicator.series:
        texts += [s.name, FREQUENCY_NAMES.get(s.frequency, ""), s.source_id]
    words = {w for text in texts for w in _words(text)}
    if not all(any(w.startswith(term) for w in words) for term in terms):
        return 0
    if f" {phrase}" in f" {name}":
        return 3
    if phrase in keywords:
        return 2
    return 1


def search_indicators(session: Session, query: str) -> SearchResults:
    """Match indicators whose name, description, theme or keywords contain every term.

    A term may be a whole word or the start of one.
    """
    terms = _words(query)
    phrase = " ".join(terms)
    if not terms:
        return SearchResults(query=query, results=[])
    scored = []
    for indicator in session.scalars(_indicators_query()):
        score = _search_score(indicator, terms, phrase)
        if score:
            scored.append((-score, indicator.sort_order, indicator))
    scored.sort(key=lambda item: (item[0], item[1]))
    return SearchResults(query=query, results=[_summary(session, ind) for *_, ind in scored])
