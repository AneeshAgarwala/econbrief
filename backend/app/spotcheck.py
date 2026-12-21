"""Spot-check stored latest values against the published source (Spec.md NFR-1).

Usage (from backend/):
    uv run python -m app.spotcheck

For ABS it uses a different request from ingestion (the latest observation only, with
labels), so it also checks that the full-history download was parsed correctly.
"""

import csv
import io
import sys
from dataclasses import dataclass
from datetime import date
from decimal import Decimal

import httpx
from sqlalchemy.orm import Session, sessionmaker

from app.db import make_engine, make_session_factory
from app.services import catalogue_data as cat
from app.services.ingest import abs as abs_source
from app.services.ingest import rba as rba_source
from app.services.ingest.fetch import FetchError, fetch_text, make_client
from app.services.ingest.periods import parse_sdmx_period
from app.services.ingest.types import ParseError
from app.services.observations import latest_observation


@dataclass(frozen=True)
class CheckResult:
    series_id: str
    status: str  # match, mismatch, missing, error
    detail: str


def abs_latest(client: httpx.Client, spec: cat.SeriesDef) -> tuple[date, Decimal]:
    url = (
        f"{abs_source.ABS_DATA_URL}/ABS,{spec.dataset}/{spec.key}"
        "?lastNObservations=1&format=csvfilewithlabels"
    )
    rows = list(csv.DictReader(io.StringIO(fetch_text(client, url))))
    rows = [r for r in rows if (r.get("OBS_VALUE") or "").strip()]
    if len(rows) != 1:
        raise ParseError(f"expected one latest observation, got {len(rows)}")
    row = rows[0]
    return parse_sdmx_period(row["TIME_PERIOD"], row["FREQ"]), Decimal(row["OBS_VALUE"])


def check_all(
    factory: sessionmaker[Session], client: httpx.Client, series: list[cat.SeriesDef]
) -> list[CheckResult]:
    results: list[CheckResult] = []
    rba_tables: dict[str, dict[str, tuple[date, Decimal]]] = {}
    for spec in series:
        with factory() as session:
            stored = latest_observation(session, spec.id)
        if stored is None:
            results.append(CheckResult(spec.id, "missing", "no stored observations"))
            continue
        try:
            if spec.source_id == cat.ABS:
                published = abs_latest(client, spec)
            else:
                if spec.dataset not in rba_tables:
                    keys = {s.key for s in series if s.dataset == spec.dataset}
                    parsed = rba_source.parse_table_csv(
                        fetch_text(client, rba_source.table_url(spec.dataset)), keys
                    )
                    rba_tables[spec.dataset] = {
                        k: (p.observations[-1].period_start, p.observations[-1].value)
                        for k, p in parsed.items()
                    }
                published = rba_tables[spec.dataset][spec.key]
        except (FetchError, ParseError) as e:
            results.append(CheckResult(spec.id, "error", str(e)))
            continue
        detail = f"stored {stored[0]} = {stored[1]}; published {published[0]} = {published[1]}"
        results.append(CheckResult(spec.id, "match" if stored == published else "mismatch", detail))
    return results


def main() -> int:
    factory = make_session_factory(make_engine())
    series = [s for _, s in cat.all_series()]
    with make_client() as client:
        results = check_all(factory, client, series)
    for r in results:
        print(f"{r.status.upper():9} {r.series_id:32} {r.detail}")
    matched = sum(r.status == "match" for r in results)
    print(f"\n{matched}/{len(results)} series match the published source.")
    return 0 if matched == len(results) else 1


if __name__ == "__main__":
    sys.exit(main())
