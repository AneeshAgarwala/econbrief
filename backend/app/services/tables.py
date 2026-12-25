"""Tables that put series of the same frequency side by side (Spec.md COMP-7)."""

from datetime import date
from decimal import Decimal

from app.schemas.catalogue import ObservationRow
from app.schemas.comparisons import CombinedTable, TableColumn, TableRow

SURVEY_NOTE = "surveyed in the middle month of each quarter"

# A series for a table: its column, its frequency (M or Q) and its rows.
TableSeries = tuple[TableColumn, str, list[ObservationRow]]


def combined_tables(series: list[TableSeries], limit: int | None = None) -> list[CombinedTable]:
    """One table for each frequency, in the order the series are given."""
    return [
        _table(frequency, [s for s in series if s[1] == frequency], limit)
        for frequency in dict.fromkeys(f for _, f, _ in series)
    ]


def period_labels(rows: list[list[ObservationRow]]) -> dict[date, str]:
    """A label for each period start. A quarter's name is used over a survey month's."""
    labels: dict[date, str] = {}
    for r in (r for one in rows for r in one):
        if r.period_start not in labels or " quarter " in r.period_label:
            labels[r.period_start] = r.period_label
    return labels


def _table(frequency: str, series: list[TableSeries], limit: int | None) -> CombinedTable:
    labels = period_labels([rows for _, _, rows in series])
    by_period = [{r.period_start: r for r in rows} for _, _, rows in series]
    starts = sorted({r.period_start for _, _, rows in series for r in rows}, reverse=True)
    columns = []
    for column, _, rows in series:
        # Job vacancies are for one month, though the row may be named after its quarter.
        renamed = any(labels[r.period_start] != r.period_label for r in rows)
        note = f"{column.subtitle}, {SURVEY_NOTE}" if renamed else column.subtitle
        columns.append(column.model_copy(update={"subtitle": note}))
    return CombinedTable(
        frequency=frequency,
        columns=columns,
        rows=[
            TableRow(
                period_start=start,
                period_label=labels[start],
                values=[_text(rows.get(start)) for rows in by_period],
            )
            for start in starts[:limit]
        ],
        total_periods=len(starts),
    )


def _text(row: ObservationRow | None) -> str | None:
    return None if row is None or row.value is None else f"{Decimal(row.display_value):,}"
