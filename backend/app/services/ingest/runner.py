"""Ingestion orchestration: fetch, parse, validate and store each catalogue series."""

import logging
from collections import defaultdict
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime

import httpx
from sqlalchemy.orm import Session, sessionmaker

from app.models import IngestionRun
from app.services import catalogue_data as cat
from app.services.catalogue_sync import sync_catalogue
from app.services.ingest import abs as abs_source
from app.services.ingest import rba as rba_source
from app.services.ingest.fetch import FetchError, fetch_text
from app.services.ingest.store import store_series
from app.services.ingest.types import ParsedSeries, ParseError
from app.services.ingest.validate import validate

log = logging.getLogger(__name__)

Clock = Callable[[], datetime]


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
    for spec, parsed_or_error in _fetch_all(client, series):
        summary.series_attempted += 1
        if isinstance(parsed_or_error, str):
            _fail(summary, spec.id, parsed_or_error)
            continue
        result = validate(parsed_or_error, spec)
        summary.warnings += [f"{spec.id}: {w}" for w in result.warnings]
        if not result.ok:
            _fail(summary, spec.id, "; ".join(result.errors))
            continue
        with factory.begin() as session:
            outcome = store_series(
                session,
                series_id=spec.id,
                parsed=parsed_or_error,
                run_id=run_id,
                retrieved_at=clock(),
            )
        summary.rows_added += outcome.rows_added
        summary.rows_revised += outcome.rows_revised
        if outcome.periods_dropped:
            summary.warnings.append(
                f"{spec.id}: {outcome.periods_dropped} stored periods no longer in source"
            )
        log.info("%s: +%d added, %d revised", spec.id, outcome.rows_added, outcome.rows_revised)

    if summary.series_failed == 0:
        summary.status = "success"
    elif summary.series_failed < summary.series_attempted:
        summary.status = "partial"
    else:
        summary.status = "failed"

    with factory.begin() as session:
        run = session.get_one(IngestionRun, run_id)
        run.finished_at = clock()
        run.status = summary.status
        run.series_attempted = summary.series_attempted
        run.series_failed = summary.series_failed
        run.rows_added = summary.rows_added
        run.rows_revised = summary.rows_revised
        run.errors = "\n".join(summary.errors)
    return summary


def _fail(summary: RunSummary, series_id: str, message: str) -> None:
    summary.series_failed += 1
    summary.errors.append(f"{series_id}: {message}")
    log.error("%s: %s", series_id, message)


def _fetch_all(
    client: httpx.Client, series: list[cat.SeriesDef]
) -> list[tuple[cat.SeriesDef, ParsedSeries | str]]:
    """Fetch and parse each series. ABS: one request per series. RBA: one per table."""
    out: list[tuple[cat.SeriesDef, ParsedSeries | str]] = []
    by_table: dict[str, list[cat.SeriesDef]] = defaultdict(list)
    for spec in series:
        if spec.source_id == cat.ABS:
            try:
                text = fetch_text(client, abs_source.series_url(spec.dataset, spec.key))
                out.append((spec, abs_source.parse_series_csv(text, spec.key)))
            except (FetchError, ParseError) as e:
                out.append((spec, str(e)))
        else:
            by_table[spec.dataset].append(spec)
    for table, specs in by_table.items():
        try:
            text = fetch_text(client, rba_source.table_url(table))
            parsed = rba_source.parse_table_csv(text, {s.key for s in specs})
            out += [(s, parsed[s.key]) for s in specs]
        except (FetchError, ParseError) as e:
            out += [(s, str(e)) for s in specs]
    return out
