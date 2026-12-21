"""RBA statistical tables: URLs and CSV parsing.

Each table CSV starts with metadata rows (Title, Description, Frequency, Type, Units,
Source, Publication date, Series ID), followed by one row per date.
"""

import csv
import io
from datetime import date, datetime
from decimal import Decimal, InvalidOperation

from app.services.ingest.periods import parse_rba_date, rba_period_start
from app.services.ingest.types import ParsedObservation, ParsedSeries, ParseError

RBA_TABLE_URL = "https://www.rba.gov.au/statistics/tables/csv"

_FREQUENCIES = {"Monthly": "M", "Quarterly": "Q"}


def table_url(table: str) -> str:
    return f"{RBA_TABLE_URL}/{table.lower()}-data.csv"


def _published(text: str) -> date | None:
    text = text.strip()
    if not text:
        return None
    try:
        return datetime.strptime(text, "%d-%b-%Y").date()
    except ValueError:
        return parse_rba_date(text)


def parse_table_csv(text: str, keys: set[str]) -> dict[str, ParsedSeries]:
    """Parse the requested series IDs from an RBA table CSV."""
    rows = list(csv.reader(io.StringIO(text.lstrip("﻿"))))
    meta: dict[str, list[str]] = {}
    data_start = None
    for i, row in enumerate(rows):
        if not row:
            continue
        label = row[0].strip()
        if label == "Series ID":
            meta[label] = row
            data_start = i + 1
            break
        meta[label] = row
    if data_start is None:
        raise ParseError("RBA table has no 'Series ID' row")
    for needed in ("Frequency", "Units"):
        if needed not in meta:
            raise ParseError(f"RBA table has no {needed!r} row")

    ids = [cell.strip() for cell in meta["Series ID"]]
    missing = keys - set(ids)
    if missing:
        raise ParseError(f"Series not found in RBA table: {sorted(missing)}")

    result: dict[str, ParsedSeries] = {}
    for key in keys:
        col = ids.index(key)

        def cell(label: str, col: int = col) -> str:
            row = meta.get(label, [])
            return row[col].strip() if col < len(row) else ""

        freq_label = cell("Frequency")
        if freq_label not in _FREQUENCIES:
            raise ParseError(f"Unsupported RBA frequency {freq_label!r} for {key}")
        frequency = _FREQUENCIES[freq_label]
        series = ParsedSeries(
            key=key,
            frequency=frequency,
            unit=cell("Units"),
            source_published=_published(cell("Publication date")),
        )
        for row in rows[data_start:]:
            if not row or col >= len(row) or not row[col].strip():
                continue
            raw = row[col].strip()
            try:
                value = Decimal(raw)
            except InvalidOperation as e:
                raise ParseError(f"Non-numeric RBA value {raw!r} for {key}") from e
            period = rba_period_start(parse_rba_date(row[0]), frequency)
            series.observations.append(ParsedObservation(period, value))
        if not series.observations:
            raise ParseError(f"RBA series {key} has no observations")
        series.observations.sort(key=lambda o: o.period_start)
        result[key] = series
    return result
