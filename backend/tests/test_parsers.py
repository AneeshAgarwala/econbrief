from datetime import date
from decimal import Decimal

import pytest

from app.services.ingest import abs as abs_source
from app.services.ingest import rba as rba_source
from app.services.ingest.types import ParseError
from tests.conftest import fixture_text

# ---------------------------------------------------------------- ABS


def test_abs_monthly_fixture_parses_sorted_with_precision() -> None:
    parsed = abs_source.parse_series_csv(
        fixture_text("abs_lf_unemployment_sa.csv"), "M13.3.1599.20.AUS.M"
    )
    assert parsed.frequency == "M"
    assert parsed.unit == "PCT"
    assert parsed.unit_multiplier == 0
    periods = [o.period_start for o in parsed.observations]
    assert periods == sorted(periods)
    assert periods[0] == date(2026, 1, 1)
    assert parsed.observations[-1].decimals == 1
    # Values are kept exactly as published by the API (unrounded).
    assert parsed.observations[-1].value == Decimal("4.83083193")


def test_abs_quarterly_fixture() -> None:
    parsed = abs_source.parse_series_csv(
        fixture_text("abs_cpiq_trimmed_mean_yy.csv"), "3.999902.20.50.Q"
    )
    assert parsed.frequency == "Q"
    assert parsed.observations[-1].period_start == date(2026, 7, 1)
    assert parsed.observations[-1].value == Decimal("3.7")


HEADER = "DATAFLOW,FREQ,TIME_PERIOD,OBS_VALUE,UNIT_MEASURE,UNIT_MULT,DECIMALS\n"


def test_abs_skips_blank_values_and_never_fills_them() -> None:
    text = HEADER + "X,M,2026-01,1.5,PCT,0,1\nX,M,2026-02,,PCT,0,1\nX,M,2026-03,1.7,PCT,0,1\n"
    parsed = abs_source.parse_series_csv(text, "k")
    assert [o.period_start.month for o in parsed.observations] == [1, 3]


@pytest.mark.parametrize(
    "text",
    [
        "DATAFLOW,TIME_PERIOD\nX,2026-01\n",  # missing columns
        HEADER + "X,M,2026-01,abc,PCT,0,1\n",  # non-numeric
        HEADER,  # no observations
        HEADER + "X,M,2026-01,1,PCT,0,1\nX,Q,2026-Q1,1,PCT,0,1\n",  # mixed series
    ],
)
def test_abs_rejects_bad_responses(text: str) -> None:
    with pytest.raises(ParseError):
        abs_source.parse_series_csv(text, "k")


def test_abs_series_url() -> None:
    assert abs_source.series_url("LF", "M13.3.1599.20.AUS.M") == (
        "https://data.api.abs.gov.au/rest/data/ABS,LF/M13.3.1599.20.AUS.M?format=csvfile"
    )


# ---------------------------------------------------------------- RBA


def test_rba_monthly_table_fixture() -> None:
    parsed = rba_source.parse_table_csv(
        fixture_text("rba_f1.1_sample.csv"), {"FIRMMCRT", "FIRMMBAB90"}
    )
    cash = parsed["FIRMMCRT"]
    assert cash.frequency == "M"
    assert cash.unit == "Per cent"
    assert cash.source_published == date(2026, 12, 1)
    assert cash.observations[-1].period_start == date(2026, 11, 1)
    assert cash.observations[-1].value == Decimal("4.83")
    assert parsed["FIRMMBAB90"].observations[-1].value == Decimal("4.93")


def test_rba_quarterly_table_fixture() -> None:
    parsed = rba_source.parse_table_csv(fixture_text("rba_g1_sample.csv"), {"GCPIAGYP"})
    yy = parsed["GCPIAGYP"]
    assert yy.frequency == "Q"
    assert yy.observations[-1].period_start == date(2026, 7, 1)
    assert yy.observations[-1].value == Decimal("3.9")


def test_rba_missing_series_is_an_error() -> None:
    with pytest.raises(ParseError, match="not found"):
        rba_source.parse_table_csv(fixture_text("rba_f1.1_sample.csv"), {"NOPE"})


@pytest.mark.parametrize(
    "text",
    [
        "Title,A\nUnits,Per cent\n",  # no Series ID row
        "Title,A\nSeries ID,X\n30/11/2026,1\n",  # no Frequency row
        "Frequency,Daily\nUnits,Per cent\nSeries ID,X\n30/11/2026,1\n",  # unsupported
        "Frequency,Monthly\nUnits,Per cent\nSeries ID,X\n30/11/2026,n/a\n",  # non-numeric
        "Frequency,Monthly\nUnits,Per cent\nSeries ID,X\n30/11/2026,\n",  # empty
    ],
)
def test_rba_rejects_bad_tables(text: str) -> None:
    with pytest.raises(ParseError):
        rba_source.parse_table_csv(text, {"X"})


def test_rba_table_url() -> None:
    assert rba_source.table_url("F1.1") == (
        "https://www.rba.gov.au/statistics/tables/csv/f1.1-data.csv"
    )
