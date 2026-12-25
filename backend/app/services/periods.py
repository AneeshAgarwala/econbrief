"""Labels and arithmetic for monthly and quarterly periods."""

from datetime import date

_MONTHS = (
    "January",
    "February",
    "March",
    "April",
    "May",
    "June",
    "July",
    "August",
    "September",
    "October",
    "November",
    "December",
)

MONTHS_PER_PERIOD = {"M": 1, "Q": 3}


def period_label(period_start: date, frequency: str) -> str:
    """Label a period following ABS conventions (Brand.md §3.2).

    'November 2026' for a month, 'September quarter 2026' for a quarter.
    """
    if frequency == "Q":
        end_month = period_start.month + 2
        return f"{_MONTHS[end_month - 1]} quarter {period_start.year}"
    return f"{_MONTHS[period_start.month - 1]} {period_start.year}"


def add_months(day: date, months: int) -> date:
    index = day.year * 12 + day.month - 1 + months
    return date(index // 12, index % 12 + 1, day.day)
