"""Period parsing. A period is stored as its first day plus the series frequency."""

import re
from datetime import date, datetime

from app.services.ingest.types import ParseError

_QUARTER = re.compile(r"^(\d{4})-Q([1-4])$")
_MONTH = re.compile(r"^(\d{4})-(\d{2})$")


def quarter_start(year: int, quarter: int) -> date:
    return date(year, 3 * (quarter - 1) + 1, 1)


def parse_sdmx_period(text: str, frequency: str) -> date:
    """Parse an SDMX TIME_PERIOD such as '2026-Q3' or '2026-10'."""
    text = text.strip()
    if frequency == "Q":
        m = _QUARTER.match(text)
        if m:
            return quarter_start(int(m.group(1)), int(m.group(2)))
    elif frequency == "M":
        m = _MONTH.match(text)
        if m and 1 <= int(m.group(2)) <= 12:
            return date(int(m.group(1)), int(m.group(2)), 1)
    raise ParseError(f"Unrecognised {frequency} period: {text!r}")


def parse_rba_date(text: str) -> date:
    """Parse an RBA date cell: '30/11/2026' or '30-Nov-2026'."""
    text = text.strip()
    for fmt in ("%d/%m/%Y", "%d-%b-%Y"):
        try:
            return datetime.strptime(text, fmt).date()
        except ValueError:
            continue
    raise ParseError(f"Unrecognised RBA date: {text!r}")


def rba_period_start(day: date, frequency: str) -> date:
    """RBA tables date each period by its last day. Convert to the period's first day."""
    if frequency == "M":
        return date(day.year, day.month, 1)
    if frequency == "Q":
        if day.month not in (3, 6, 9, 12):
            raise ParseError(f"Quarterly RBA date not at quarter end: {day.isoformat()}")
        return quarter_start(day.year, day.month // 3)
    raise ParseError(f"Unsupported frequency: {frequency!r}")


def is_aligned(period: date, frequency: str) -> bool:
    """True if `period` is a valid first day for the frequency."""
    if period.day != 1:
        return False
    return frequency == "M" or (frequency == "Q" and period.month in (1, 4, 7, 10))


def next_period(period: date, frequency: str) -> date:
    step = 1 if frequency == "M" else 3
    month = period.month - 1 + step
    return date(period.year + month // 12, month % 12 + 1, 1)
