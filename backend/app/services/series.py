"""A series' observations for exploration: rows, chart and CSV export (EXPL-1 to EXPL-3)."""

import csv
import io
from dataclasses import dataclass
from datetime import date

from sqlalchemy.orm import Session

from app.models import Indicator, Series, Source
from app.schemas.catalogue import ObservationRow, SeriesObservations
from app.services.catalogue import (
    NotFoundError,
    build_series_info,
    display_value,
    period_label,
)
from app.services.charts import line_chart
from app.services.observations import current_observations


class InvalidRangeError(ValueError):
    """Raised when a requested date range is empty by construction (start after end)."""


@dataclass(frozen=True)
class CsvExport:
    filename: str
    text: str


def _load(session: Session, series_id: str) -> tuple[Series, Indicator, Source]:
    series = session.get(Series, series_id)
    if series is None:
        raise NotFoundError(f"No series with ID {series_id!r}")
    source = session.get(Source, series.source_id)
    if source is None:  # pragma: no cover - prevented by the foreign key
        raise NotFoundError(f"No source with ID {series.source_id!r}")
    return series, series.indicator, source


def get_observations(
    session: Session, series_id: str, start: date | None = None, end: date | None = None
) -> SeriesObservations:
    """Current observations in [start, end], with a chart of exactly those rows."""
    if start and end and start > end:
        raise InvalidRangeError("The start date must be on or before the end date.")
    series, indicator, source = _load(session, series_id)
    info = build_series_info(session, series, source)
    rows = [
        ObservationRow(
            period_start=o.period_start,
            period_label=period_label(o.period_start, series.frequency),
            value=str(o.value),
            display_value=display_value(o.value, o.decimals),
            release_tag=o.release_tag,
        )
        for o in current_observations(session, series_id, start, end)
    ]
    return SeriesObservations(
        series=info,
        indicator_id=indicator.id,
        indicator_name=indicator.name,
        start=start,
        end=end,
        observations=rows,
        chart=line_chart(info, rows),
    )


def observations_csv(
    session: Session, series_id: str, start: date | None = None, end: date | None = None
) -> CsvExport:
    """The observations as CSV, after a metadata header (Spec.md EXPL-3)."""
    data = get_observations(session, series_id, start, end)
    s = data.series
    rows = data.observations
    covered = f"{rows[0].period_label} to {rows[-1].period_label}" if rows else "No observations"
    retrieved = s.last_retrieved_at.isoformat() if s.last_retrieved_at else "Not yet retrieved"
    header = [
        ["EconBrief data export"],
        ["Indicator", data.indicator_name],
        ["Series", s.name],
        ["Measure", s.measure],
        ["Unit", s.unit],
        ["Seasonal adjustment", s.seasonal_adjustment],
        ["Frequency", {"M": "Monthly", "Q": "Quarterly"}.get(s.frequency, s.frequency)],
        ["Source", s.source.name],
        ["Source dataset", s.source_dataset],
        ["Series ID", s.source_key],
        ["EconBrief series ID", s.id],
        ["Source URL", s.source_url],
        ["Latest retrieval (UTC)", retrieved],
        ["Latest release", s.release_tag or ""],
        ["Licence", s.source.licence],
        ["Attribution", s.source.attribution],
        ["Periods", covered],
        ["Values", "Value is rounded to the published precision. Unrounded value is as stored."],
        [],
        ["Period", "Period start", "Value", "Unrounded value", "Release"],
    ]
    out = io.StringIO()
    writer = csv.writer(out, lineterminator="\n")
    writer.writerows(header)
    writer.writerows(
        [r.period_label, r.period_start.isoformat(), r.display_value, r.value, r.release_tag]
        for r in rows
    )
    parts = [s.id, start.isoformat() if start else "", end.isoformat() if end else ""]
    filename = "econbrief_" + "_".join(p for p in parts if p) + ".csv"
    return CsvExport(filename=filename, text=out.getvalue())
