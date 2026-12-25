"""Reading observations. The current value of a period is the one from its latest release.

A null value records that the source withdrew the period, so it has no current value.
"""

from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Observation, Release


def current_values(session: Session, series_id: str) -> dict[date, Decimal]:
    """Map each period to its value in the most recent release that contains it."""
    latest = (
        select(Observation.period_start, func.max(Observation.release_id).label("release_id"))
        .where(Observation.series_id == series_id)
        .group_by(Observation.period_start)
        .subquery()
    )
    rows = session.execute(
        select(Observation.period_start, Observation.value).join(
            latest,
            (Observation.period_start == latest.c.period_start)
            & (Observation.release_id == latest.c.release_id)
            & (Observation.series_id == series_id),
        )
    )
    return {period: value for period, value in rows if value is not None}


def latest_observation(session: Session, series_id: str) -> tuple[date, Decimal] | None:
    """The most recent period and its current value, or None if the series is empty."""
    values = current_values(session, series_id)
    if not values:
        return None
    period = max(values)
    return period, values[period]


@dataclass(frozen=True)
class LatestObservation:
    period_start: date
    value: Decimal
    decimals: int | None


def latest_with_precision(session: Session, series_id: str) -> LatestObservation | None:
    """The most recent period's current value and its published precision.

    The current value of a period is the one in the latest release containing it, so
    ordering by period, then release, puts it first.
    """
    rows = session.execute(
        select(Observation.period_start, Observation.value, Observation.decimals)
        .where(Observation.series_id == series_id)
        .order_by(Observation.period_start.desc(), Observation.release_id.desc())
    )
    withdrawn = None
    for period, value, decimals in rows:
        if value is None:
            withdrawn = period
        elif period != withdrawn:
            return LatestObservation(period, value, decimals)
    return None


def latest_release(session: Session, series_id: str) -> Release | None:
    """The most recent release (a retrieval that added or revised rows) of a series."""
    return session.scalars(
        select(Release).where(Release.series_id == series_id).order_by(Release.id.desc()).limit(1)
    ).first()


@dataclass(frozen=True)
class CurrentObservation:
    """A period's current value with the provenance of the release it came from."""

    period_start: date
    value: Decimal
    decimals: int | None
    release_tag: str
    retrieved_at: datetime


def current_observations(
    session: Session,
    series_id: str,
    start: date | None = None,
    end: date | None = None,
) -> list[CurrentObservation]:
    """Each period's current value in date order, optionally limited to [start, end]."""
    latest = (
        select(Observation.period_start, func.max(Observation.release_id).label("release_id"))
        .where(Observation.series_id == series_id)
        .group_by(Observation.period_start)
    )
    if start is not None:
        latest = latest.where(Observation.period_start >= start)
    if end is not None:
        latest = latest.where(Observation.period_start <= end)
    sub = latest.subquery()
    rows = session.execute(
        select(
            Observation.period_start,
            Observation.value,
            Observation.decimals,
            Release.release_tag,
            Release.retrieved_at,
        )
        .join(
            sub,
            (Observation.period_start == sub.c.period_start)
            & (Observation.release_id == sub.c.release_id)
            & (Observation.series_id == series_id),
        )
        .join(Release, Release.id == Observation.release_id)
        .order_by(Observation.period_start)
    )
    return [
        CurrentObservation(period, value, decimals, tag, retrieved_at)
        for period, value, decimals, tag, retrieved_at in rows
        if value is not None
    ]
