"""Ingestion orchestration: fetch, parse, validate and store each catalogue series."""

import logging
from collections import defaultdict
from collections.abc import Callable, Iterator
from dataclasses import dataclass, field
from datetime import UTC, datetime
from decimal import Decimal
from functools import partial

import httpx
from sqlalchemy.orm import Session, sessionmaker

from app.models import IngestionRun, Series
from app.services import catalogue_data as cat
from app.services.catalogue_sync import sync_catalogue
from app.services.ingest import abs as abs_source
from app.services.ingest import rba as rba_source
from app.services.ingest.fetch import FetchError, fetch_text
from app.services.ingest.store import StoreOutcome, store_series
from app.services.ingest.types import ParsedSeries, ParseError
from app.services.ingest.validate import validate
from app.services.observations import current_values

log = logging.getLogger(__name__)

Clock = Callable[[], datetime]

# A source that suddenly lacks more periods than this is more likely broken than revised.
MAX_WITHDRAWN = 4

# Revisions larger than these are stored, but reported so that someone looks at them.
LARGE_REVISION_POINTS = Decimal(1)  # for series in per cent
LARGE_REVISION_SHARE = Decimal("0.05")  # of the old value, for indexes and levels


def _utc_now() -> datetime:
    return datetime.now(UTC)


@dataclass
class RunSummary:
    run_id: int
    status: str
    series_attempted: int = 0
    series_failed: int = 0
    rows_added: int = 0
    rows_revised: int = 0
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)


def select_series(
    source: str | None = None, series_ids: set[str] | None = None
) -> list[cat.SeriesDef]:
    """Catalogue series filtered by source and/or ID. Unknown IDs raise ValueError."""
    chosen = [s for _, s in cat.all_series()]
    if series_ids:
        known = {s.id for s in chosen}
        unknown = series_ids - known
        if unknown:
            raise ValueError(f"Unknown series: {sorted(unknown)}")
        chosen = [s for s in chosen if s.id in series_ids]
    if source:
        chosen = [s for s in chosen if s.source_id == source]
    return chosen


def run_ingestion(
    factory: sessionmaker[Session],
    client: httpx.Client,
    series: list[cat.SeriesDef],
    *,
    clock: Clock = _utc_now,
) -> RunSummary:
    with factory.begin() as session:
        sync_catalogue(session)
        run = IngestionRun(started_at=clock(), status="running")
        session.add(run)
        session.flush()
        run_id = run.id

    summary = RunSummary(run_id=run_id, status="running")
    try:
        for spec, parsed_or_error in _fetch_all(client, series):
            summary.series_attempted += 1
            if isinstance(parsed_or_error, str):
                _fail(summary, spec.id, parsed_or_error)
                continue
            try:
                _update_series(factory, summary, spec, parsed_or_error, clock)
            except Exception as e:  # one series must not stop the others
                log.exception("%s: unexpected error", spec.id)
                _fail(summary, spec.id, f"{type(e).__name__}: {e}")
        if summary.series_failed == 0:
            summary.status = "success"
        elif summary.series_failed < summary.series_attempted:
            summary.status = "partial"
        else:
            summary.status = "failed"
    finally:
        if summary.status == "running":  # interrupted
            summary.status = "failed"
            summary.errors.append("The run stopped before it finished.")
        _close_run(factory, summary, clock())
    return summary


def _update_series(
    factory: sessionmaker[Session],
    summary: RunSummary,
    spec: cat.SeriesDef,
    parsed: ParsedSeries,
    clock: Clock,
) -> None:
    """Validate one series and store what changed."""
    result = validate(parsed, spec)
    summary.warnings += [f"{spec.id}: {w}" for w in result.warnings]
    if not result.ok:
        _fail(summary, spec.id, "; ".join(result.errors))
        return
    now = clock()
    with factory.begin() as session:
        missing = set(current_values(session, spec.id)) - {
            o.period_start for o in parsed.observations
        }
        if len(missing) > MAX_WITHDRAWN:
            _fail(
                summary,
                spec.id,
                f"{len(missing)} stored periods are missing from the source, first "
                f"{min(missing)}. Nothing was stored. Check the source before accepting this.",
            )
            return
        outcome = store_series(
            session,
            series_id=spec.id,
            parsed=parsed,
            run_id=summary.run_id,
            retrieved_at=now,
            full_history=True,
        )
        session.get_one(Series, spec.id).last_checked_at = now
    summary.rows_added += outcome.rows_added
    summary.rows_revised += outcome.rows_revised
    if outcome.periods_dropped:
        summary.warnings.append(
            f"{spec.id}: the source withdrew {outcome.periods_dropped} stored periods"
        )
    if warning := _large_revision(outcome, spec.unit):
        summary.warnings.append(f"{spec.id}: {warning}")
    log.info("%s: +%d added, %d revised", spec.id, outcome.rows_added, outcome.rows_revised)


def _large_revision(outcome: StoreOutcome, unit: str) -> str | None:
    if outcome.largest_revision is None:
        return None
    period, old, new = outcome.largest_revision
    limit = LARGE_REVISION_POINTS if unit.startswith("%") else abs(old) * LARGE_REVISION_SHARE
    if abs(new - old) <= limit:
        return None
    return f"large revision, {period}: {old} is now {new}"


def _close_run(factory: sessionmaker[Session], summary: RunSummary, now: datetime) -> None:
    with factory.begin() as session:
        run = session.get_one(IngestionRun, summary.run_id)
        run.finished_at = now
        run.status = summary.status
        run.series_attempted = summary.series_attempted
        run.series_failed = summary.series_failed
        run.rows_added = summary.rows_added
        run.rows_revised = summary.rows_revised
        run.errors = "\n".join(summary.errors)


def _fail(summary: RunSummary, series_id: str, message: str) -> None:
    summary.series_failed += 1
    summary.errors.append(f"{series_id}: {message}")
    log.error("%s: %s", series_id, message)


def _fetch_all(
    client: httpx.Client, series: list[cat.SeriesDef]
) -> Iterator[tuple[cat.SeriesDef, ParsedSeries | str]]:
    """Fetch and parse each series in turn, so that each is stored before the next request.

    ABS: one request per series. RBA: one per table. Any failure is yielded as its message.
    """
    by_table: dict[str, list[cat.SeriesDef]] = defaultdict(list)
    for spec in series:
        if spec.source_id == cat.ABS:
            yield spec, _attempt(partial(_fetch_abs, client, spec))
        else:
            by_table[spec.dataset].append(spec)
    for table, specs in by_table.items():
        parsed = _attempt(partial(_fetch_rba, client, table, specs))
        for spec in specs:
            yield spec, parsed if isinstance(parsed, str) else parsed[spec.key]


def _fetch_abs(client: httpx.Client, spec: cat.SeriesDef) -> ParsedSeries:
    text = fetch_text(client, abs_source.series_url(spec.dataset, spec.key))
    return abs_source.parse_series_csv(text, spec.key)


def _fetch_rba(
    client: httpx.Client, table: str, specs: list[cat.SeriesDef]
) -> dict[str, ParsedSeries]:
    text = fetch_text(client, rba_source.table_url(table))
    return rba_source.parse_table_csv(text, {s.key for s in specs})


def _attempt[T](read: Callable[[], T]) -> T | str:
    """The result, or the error message. A malformed file must not stop the other series."""
    try:
        return read()
    except (FetchError, ParseError) as e:
        return str(e)
    except Exception as e:
        log.exception("unexpected error while reading a source")
        return f"{type(e).__name__}: {e}"
