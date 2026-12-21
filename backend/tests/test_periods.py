from datetime import date

import pytest

from app.services.ingest.periods import (
    is_aligned,
    next_period,
    parse_rba_date,
    parse_sdmx_period,
    rba_period_start,
)
from app.services.ingest.types import ParseError


@pytest.mark.parametrize(
    ("text", "freq", "expected"),
    [
        ("2026-Q3", "Q", date(2026, 7, 1)),
        ("1948-Q1", "Q", date(1948, 1, 1)),
        ("2026-10", "M", date(2026, 10, 1)),
    ],
)
def test_parse_sdmx_period(text: str, freq: str, expected: date) -> None:
    assert parse_sdmx_period(text, freq) == expected


@pytest.mark.parametrize(("text", "freq"), [("2026-13", "M"), ("2026-Q5", "Q"), ("2026", "A")])
def test_parse_sdmx_period_rejects_bad_input(text: str, freq: str) -> None:
    with pytest.raises(ParseError):
        parse_sdmx_period(text, freq)


def test_parse_rba_date_both_formats() -> None:
    assert parse_rba_date("30/11/2026") == date(2026, 11, 30)
    assert parse_rba_date("30-Nov-2026") == date(2026, 11, 30)
    with pytest.raises(ParseError):
        parse_rba_date("2026-11-30")


def test_rba_period_start() -> None:
    assert rba_period_start(date(2026, 11, 30), "M") == date(2026, 11, 1)
    assert rba_period_start(date(2026, 9, 30), "Q") == date(2026, 7, 1)
    with pytest.raises(ParseError):
        rba_period_start(date(2026, 8, 31), "Q")
    with pytest.raises(ParseError):
        rba_period_start(date(2026, 8, 31), "D")


def test_alignment_and_next_period() -> None:
    assert is_aligned(date(2026, 4, 1), "Q")
    assert not is_aligned(date(2026, 5, 1), "Q")
    assert not is_aligned(date(2026, 5, 2), "M")
    assert next_period(date(2026, 12, 1), "M") == date(2027, 1, 1)
    assert next_period(date(2026, 10, 1), "Q") == date(2027, 1, 1)
