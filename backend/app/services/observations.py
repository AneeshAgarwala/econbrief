"""Reading observations. The current value of a period is the one from its latest release."""

from datetime import date
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Observation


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
    return {period: value for period, value in rows}


def latest_observation(session: Session, series_id: str) -> tuple[date, Decimal] | None:
    """The most recent period and its current value, or None if the series is empty."""
    values = current_values(session, series_id)
    if not values:
        return None
    period = max(values)
    return period, values[period]
