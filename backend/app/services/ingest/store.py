"""Store parsed observations as a new release. Revisions never overwrite (Spec.md DATA-3)."""

from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal

from sqlalchemy.orm import Session

from app.models import Observation, Release
from app.services.ingest.types import ParsedSeries
from app.services.observations import current_values


@dataclass(frozen=True)
class StoreOutcome:
    release_id: int | None
    rows_added: int
    rows_revised: int
    periods_dropped: int  # in the database but no longer in the source
    largest_revision: tuple[date, Decimal, Decimal] | None = None  # period, old, new


def store_series(
    session: Session,
    *,
    series_id: str,
    parsed: ParsedSeries,
    run_id: int,
    retrieved_at: datetime,
    full_history: bool = False,
) -> StoreOutcome:
    """Write new and revised observations under one new release. No changes, no release.

    With `full_history`, `parsed` is everything the source publishes, so a stored period
    missing from it was withdrawn. That is a revision too: a new row with no value, and the
    old value stays in its own release.
    """
    existing = current_values(session, series_id)
    added = [o for o in parsed.observations if o.period_start not in existing]
    revised = [
        o
        for o in parsed.observations
        if o.period_start in existing and existing[o.period_start] != o.value
    ]
    incoming = {o.period_start for o in parsed.observations}
    dropped = sorted(set(existing) - incoming)
    withdrawn = dropped if full_history else []

    if not added and not revised and not withdrawn:
        return StoreOutcome(None, 0, 0, len(dropped))

    release = Release(
        series_id=series_id,
        run_id=run_id,
        retrieved_at=retrieved_at,
        source_published=parsed.source_published,
        release_tag=_release_tag(parsed, retrieved_at),
        rows_added=len(added),
        rows_revised=len(revised) + len(withdrawn),
    )
    session.add(release)
    session.flush()
    session.add_all(
        Observation(
            series_id=series_id,
            period_start=o.period_start,
            value=o.value,
            decimals=o.decimals,
            release_id=release.id,
        )
        for o in added + revised
    )
    session.add_all(
        Observation(series_id=series_id, period_start=p, value=None, release_id=release.id)
        for p in withdrawn
    )
    changes = [(o.period_start, existing[o.period_start], o.value) for o in revised]
    return StoreOutcome(
        release.id,
        len(added),
        len(revised) + len(withdrawn),
        len(dropped),
        max(changes, key=lambda c: abs(c[2] - c[1]), default=None),
    )


def _release_tag(parsed: ParsedSeries, retrieved_at: datetime) -> str:
    if parsed.source_published:
        return f"published-{parsed.source_published.isoformat()}"
    return f"retrieved-{retrieved_at.strftime('%Y-%m-%dT%H%MZ')}"
