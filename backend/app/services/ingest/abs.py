"""ABS Data API: request URLs and SDMX-CSV parsing."""

import csv
import io
from decimal import Decimal, InvalidOperation

from app.services.ingest.periods import parse_sdmx_period
from app.services.ingest.types import ParsedObservation, ParsedSeries, ParseError

ABS_DATA_URL = "https://data.api.abs.gov.au/rest/data"


def series_url(dataflow: str, key: str) -> str:
    """URL for one series' full history as SDMX-CSV."""
    return f"{ABS_DATA_URL}/ABS,{dataflow}/{key}?format=csvfile"


def parse_series_csv(text: str, key: str) -> ParsedSeries:
    """Parse an SDMX-CSV response that must contain exactly one series."""
    reader = csv.DictReader(io.StringIO(text.lstrip("﻿")))
    required = {"TIME_PERIOD", "OBS_VALUE", "FREQ", "UNIT_MEASURE"}
    if reader.fieldnames is None or not required.issubset(reader.fieldnames):
        raise ParseError(f"ABS response for {key} is missing columns {sorted(required)}")

    frequencies: set[str] = set()
    units: set[str] = set()
    multipliers: set[str] = set()
    observations: list[ParsedObservation] = []
    for row in reader:
        raw = (row.get("OBS_VALUE") or "").strip()
        if not raw:
            continue  # missing observation: never filled in
        freq = row["FREQ"].strip()
        frequencies.add(freq)
        units.add(row["UNIT_MEASURE"].strip())
        multipliers.add((row.get("UNIT_MULT") or "0").strip() or "0")
        try:
            value = Decimal(raw)
        except InvalidOperation as e:
            raise ParseError(f"Non-numeric ABS value {raw!r} for {key}") from e
        decimals_text = (row.get("DECIMALS") or "").strip()
        if decimals_text and not decimals_text.isdecimal():
            raise ParseError(f"Unrecognised ABS DECIMALS {decimals_text!r} for {key}")
        observations.append(
            ParsedObservation(
                period_start=parse_sdmx_period(row["TIME_PERIOD"], freq),
                value=value,
                decimals=int(decimals_text) if decimals_text else None,
            )
        )

    if not observations:
        raise ParseError(f"ABS response for {key} has no observations")
    if len(frequencies) != 1 or len(units) != 1 or len(multipliers) != 1:
        raise ParseError(
            f"ABS response for {key} mixes series: freq={frequencies} unit={units} "
            f"mult={multipliers}"
        )
    return ParsedSeries(
        key=key,
        frequency=frequencies.pop(),
        unit=units.pop(),
        unit_multiplier=int(multipliers.pop()),
        observations=sorted(observations, key=lambda o: o.period_start),
    )
