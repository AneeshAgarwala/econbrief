"""Spot-check the latest stored periods of each series against the published source (Spec.md NFR-1).

Usage (from backend/):
    uv run python -m app.spotcheck

For ABS it uses a different request from ingestion (recent observations only, with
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
from app.services.observations import current_values

PERIODS = 8  # latest periods checked, so that recent revisions are covered too


@dataclass(frozen=True)
class CheckResult:
    series_id: str
    status: str  # match, mismatch, missing, error
    detail: str


def abs_latest(client: httpx.Client, spec: cat.SeriesDef) -> dict[date, Decimal]:
    url = (
        f"{abs_source.ABS_DATA_URL}/ABS,{spec.dataset}/{spec.key}"
        f"?lastNObservations={PERIODS}&format=csvfilewithlabels"
    )
    rows = list(csv.DictReader(io.StringIO(fetch_text(client, url))))
    rows = [r for r in rows if (r.get("OBS_VALUE") or "").strip()]
    if not rows:
        raise ParseError("the source returned no observations")
    return {parse_sdmx_period(r["TIME_PERIOD"], r["FREQ"]): Decimal(r["OBS_VALUE"]) for r in rows}


def compare(stored: dict[date, Decimal], published: dict[date, Decimal]) -> tuple[bool, str]:
    """Whether the stored values from the first published period on are the published ones."""
    first, last = min(published), max(published)
    recent = {p: v for p, v in stored.items() if p >= first}
    differ = [
        f"{p}: stored {recent.get(p, 'nothing')}, published {published.get(p, 'nothing')}"
        for p in sorted(recent.keys() | published.keys())
        if recent.get(p) != published.get(p)
    ]
    if differ:
        return False, "; ".join(differ)
    return True, f"{len(published)} periods to {last} = {published[last]}"


def check_all(
    factory: sessionmaker[Session], client: httpx.Client, series: list[cat.SeriesDef]
) -> list[CheckResult]:
    results: list[CheckResult] = []
    rba_tables: dict[str, dict[str, dict[date, Decimal]]] = {}
    for spec in series:
        with factory() as session:
            stored = current_values(session, spec.id)
        if not stored:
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
                        k: {o.period_start: o.value for o in p.observations[-PERIODS:]}
                        for k, p in parsed.items()
                    }
                published = rba_tables[spec.dataset][spec.key]
        except (FetchError, ParseError) as e:
            results.append(CheckResult(spec.id, "error", str(e)))
            continue
        matches, detail = compare(stored, published)
        results.append(CheckResult(spec.id, "match" if matches else "mismatch", detail))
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
