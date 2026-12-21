from dataclasses import replace
from datetime import date
from decimal import Decimal

from app.services.catalogue_data import ORIG, SeriesDef
from app.services.ingest.types import ParsedObservation, ParsedSeries
from app.services.ingest.validate import validate

SPEC = SeriesDef(
    id="test",
    source_id="ABS",
    dataset="X",
    key="k",
    name="Test",
    measure="Rate",
    unit="%",
    source_unit="PCT",
    frequency="M",
    seasonal_adjustment=ORIG,
)


def series(*items: tuple[date, str], freq: str = "M", unit: str = "PCT") -> ParsedSeries:
    return ParsedSeries(
        key="k",
        frequency=freq,
        unit=unit,
        observations=[ParsedObservation(p, Decimal(v)) for p, v in items],
    )


def test_valid_series_passes() -> None:
    result = validate(series((date(2026, 1, 1), "4.1"), (date(2026, 2, 1), "4.2")), SPEC)
    assert result.ok
    assert result.warnings == []


def test_metadata_mismatches_are_errors() -> None:
    parsed = series((date(2026, 1, 1), "4.1"), freq="Q", unit="NUM")
    parsed.unit_multiplier = 3
    errors = validate(parsed, SPEC).errors
    assert any("frequency" in e for e in errors)
    assert any("unit 'NUM'" in e for e in errors)
    assert any("multiplier" in e for e in errors)


def test_empty_duplicates_misaligned_and_out_of_range() -> None:
    assert not validate(series(), SPEC).ok
    dup = series((date(2026, 1, 1), "1"), (date(2026, 1, 1), "1"))
    assert "duplicate periods" in validate(dup, SPEC).errors
    misaligned = series((date(2026, 1, 15), "1"))
    assert any("not aligned" in e for e in validate(misaligned, SPEC).errors)
    out = series((date(2026, 1, 1), "250"))
    assert any("outside" in e for e in validate(out, SPEC).errors)


def test_negative_index_is_error() -> None:
    spec = replace(SPEC, unit="index", source_unit="IN")
    assert not validate(series((date(2026, 1, 1), "-1"), unit="IN"), spec).ok


def test_gaps_error_unless_allowed() -> None:
    gappy = series((date(2026, 1, 1), "1"), (date(2026, 4, 1), "1"))
    result = validate(gappy, SPEC)
    assert any("missing periods" in e for e in result.errors)
    allowed = validate(gappy, replace(SPEC, allow_gaps=True))
    assert allowed.ok
    assert "2 missing periods" in allowed.warnings[0]
