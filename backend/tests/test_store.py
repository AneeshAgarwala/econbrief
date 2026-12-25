from datetime import UTC, date, datetime
from decimal import Decimal

import pytest
from sqlalchemy import func, select
from sqlalchemy.orm import Session, sessionmaker

from app.models import IngestionRun, Observation, Release
from app.services.ingest.store import StoreOutcome, store_series
from app.services.ingest.types import ParsedObservation, ParsedSeries
from app.services.observations import (
    current_observations,
    current_values,
    latest_observation,
    latest_with_precision,
)

SERIES_ID = "unemployment-rate-sa"
NOW = datetime(2026, 12, 18, tzinfo=UTC)


def parsed(*values: tuple[int, str], published: date | None = None) -> ParsedSeries:
    return ParsedSeries(
        key="k",
        frequency="M",
        unit="PCT",
        source_published=published,
        observations=[ParsedObservation(date(2026, m, 1), Decimal(v), 1) for m, v in values],
    )


def new_run(session: Session) -> int:
    run = IngestionRun(started_at=NOW, status="running")
    session.add(run)
    session.flush()
    return run.id


def test_first_store_adds_everything(seeded_factory: sessionmaker[Session]) -> None:
    with seeded_factory.begin() as s:
        out = store_series(
            s,
            series_id=SERIES_ID,
            parsed=parsed((1, "4.1"), (2, "4.2")),
            run_id=new_run(s),
            retrieved_at=NOW,
        )
    assert (out.rows_added, out.rows_revised) == (2, 0)
    with seeded_factory() as s:
        assert current_values(s, SERIES_ID) == {
            date(2026, 1, 1): Decimal("4.1"),
            date(2026, 2, 1): Decimal("4.2"),
        }
        tag = s.scalars(select(Release.release_tag)).one()
        assert tag == "retrieved-2026-12-18T0000Z"


def test_unchanged_data_creates_no_release(seeded_factory: sessionmaker[Session]) -> None:
    for _ in range(2):
        with seeded_factory.begin() as s:
            out = store_series(
                s,
                series_id=SERIES_ID,
                parsed=parsed((1, "4.1")),
                run_id=new_run(s),
                retrieved_at=NOW,
            )
    assert out.release_id is None
    with seeded_factory() as s:
        assert s.scalar(select(func.count()).select_from(Release)) == 1


def test_revision_adds_new_row_and_keeps_old(seeded_factory: sessionmaker[Session]) -> None:
    with seeded_factory.begin() as s:
        store_series(
            s,
            series_id=SERIES_ID,
            parsed=parsed((1, "4.1"), (2, "4.2")),
            run_id=new_run(s),
            retrieved_at=NOW,
        )
    with seeded_factory.begin() as s:
        out = store_series(
            s,
            series_id=SERIES_ID,
            parsed=parsed((2, "4.3"), (3, "4.4"), published=date(2026, 12, 18)),
            run_id=new_run(s),
            retrieved_at=NOW,
        )
    assert (out.rows_added, out.rows_revised, out.periods_dropped) == (1, 1, 1)
    with seeded_factory() as s:
        values = current_values(s, SERIES_ID)
        assert values[date(2026, 2, 1)] == Decimal("4.3")  # revised value is current
        assert values[date(2026, 1, 1)] == Decimal("4.1")  # untouched period kept
        history = s.scalars(
            select(Observation.value).where(Observation.period_start == date(2026, 2, 1))
        ).all()
        assert set(history) == {Decimal("4.2"), Decimal("4.3")}  # never overwritten
        assert latest_observation(s, SERIES_ID) == (date(2026, 3, 1), Decimal("4.4"))
        tags = s.scalars(select(Release.release_tag).order_by(Release.id)).all()
        assert tags[-1] == "published-2026-12-18"


def test_latest_observation_empty(seeded_factory: sessionmaker[Session]) -> None:
    with seeded_factory() as s:
        assert latest_observation(s, SERIES_ID) is None


def test_decimal_text_round_trip_and_type_check(seeded_factory: sessionmaker[Session]) -> None:
    with seeded_factory.begin() as s:
        store_series(
            s,
            series_id=SERIES_ID,
            parsed=parsed((1, "4.83083193")),
            run_id=new_run(s),
            retrieved_at=NOW,
        )
    with seeded_factory() as s:
        assert current_values(s, SERIES_ID)[date(2026, 1, 1)] == Decimal("4.83083193")
    with seeded_factory() as s, pytest.raises(Exception, match="expects Decimal"):
        s.add(
            Observation(series_id=SERIES_ID, period_start=date(2026, 5, 1), value=4.8, release_id=1)
        )
        s.flush()


def test_withdrawn_period_is_recorded_and_no_longer_current(
    seeded_factory: sessionmaker[Session],
) -> None:
    def store(*values: tuple[int, str]) -> StoreOutcome:
        with seeded_factory.begin() as s:
            return store_series(
                s,
                series_id=SERIES_ID,
                parsed=parsed(*values),
                run_id=new_run(s),
                retrieved_at=NOW,
                full_history=True,
            )

    store((1, "4.1"), (2, "9.9"))
    out = store((1, "4.1"))
    assert (out.rows_added, out.rows_revised, out.periods_dropped) == (0, 1, 1)
    with seeded_factory() as s:
        latest = latest_with_precision(s, SERIES_ID)
        assert latest is not None and latest.period_start == date(2026, 1, 1)
        assert list(current_values(s, SERIES_ID)) == [date(2026, 1, 1)]
        assert [o.period_start for o in current_observations(s, SERIES_ID)] == [date(2026, 1, 1)]
        history = s.scalars(
            select(Observation.value).where(Observation.period_start == date(2026, 2, 1))
        ).all()
        assert set(history) == {Decimal("9.9"), None}  # the old value is kept

    assert store((1, "4.1")).release_id is None  # already recorded
    assert store((1, "4.1"), (2, "4.2")).rows_added == 1  # published again
    with seeded_factory() as s:
        assert latest_observation(s, SERIES_ID) == (date(2026, 2, 1), Decimal("4.2"))
