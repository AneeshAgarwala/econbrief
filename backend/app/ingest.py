"""Command-line ingestion.

Usage (from backend/):
    uv run python -m app.ingest                     # every pilot series
    uv run python -m app.ingest --source RBA        # one source
    uv run python -m app.ingest --series unemployment-rate-sa cash-rate-target-m
    uv run python -m app.ingest --last-run          # show the last run
"""

import argparse
import logging
import sys

from sqlalchemy import select

from app.db import make_engine, make_session_factory
from app.models import IngestionRun
from app.services.ingest.fetch import make_client
from app.services.ingest.runner import run_ingestion, select_series


def _print_last_run() -> int:
    factory = make_session_factory(make_engine())
    with factory() as session:
        run = session.scalars(select(IngestionRun).order_by(IngestionRun.id.desc())).first()
        ok = session.scalars(
            select(IngestionRun)
            .where(IngestionRun.status == "success")
            .order_by(IngestionRun.id.desc())
        ).first()
    if run is None:
        print("No ingestion runs yet.")
        return 0
    print(
        f"Last run #{run.id}: {run.status}, started {run.started_at:%Y-%m-%d %H:%M} UTC, "
        f"{run.series_attempted} series, {run.series_failed} failed, "
        f"+{run.rows_added} added, {run.rows_revised} revised"
    )
    if ok is not None:
        print(f"Last fully successful run: #{ok.id}, {ok.started_at:%Y-%m-%d %H:%M} UTC")
    if run.errors:
        print("Errors:\n" + run.errors)
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Ingest EconBrief pilot series.")
    parser.add_argument("--source", choices=["ABS", "RBA"])
    parser.add_argument("--series", nargs="+", metavar="ID")
    parser.add_argument("--last-run", action="store_true", help="show the last run and exit")
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")

    if args.last_run:
        return _print_last_run()

    try:
        series = select_series(args.source, set(args.series) if args.series else None)
    except ValueError as e:
        parser.error(str(e))
    factory = make_session_factory(make_engine())
    with make_client() as client:
        summary = run_ingestion(factory, client, series)

    print(
        f"Run #{summary.run_id}: {summary.status}. {summary.series_attempted} series, "
        f"{summary.series_failed} failed, +{summary.rows_added} added, "
        f"{summary.rows_revised} revised."
    )
    for warning in summary.warnings:
        print(f"WARNING {warning}")
    for error in summary.errors:
        print(f"ERROR {error}")
    return 0 if summary.status == "success" else 1


if __name__ == "__main__":
    sys.exit(main())
