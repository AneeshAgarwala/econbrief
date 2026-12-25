"""A series' observations for exploration: rows, chart and CSV export (EXPL-1 to EXPL-5)."""

import csv
import io
from dataclasses import dataclass
from datetime import date

from sqlalchemy.orm import Session

from app.models import Indicator, Series, Source
from app.schemas.catalogue import (
    ObservationRow,
    SeriesInfo,
    SeriesObservations,
    TransformationOption,
)
from app.services.catalogue import (
    FREQUENCY_NAMES,
    NotFoundError,
    build_series_info,
    display_value,
)
from app.services.catalogue_data import label_frequency, published_decimals
from app.services.charts import ChartText, line_chart
from app.services.guidance_data import breaks_for
from app.services.observations import current_observations
from app.services.periods import period_label
from app.services.transforms import (
    CALCULATED_NOTE,
    DISPLAY_DECIMALS,
    UNROUNDED_DECIMALS,
    Transformation,
    TransformationNotAvailableError,
    available,
    label,
    pct_changes,
    round_to,
)


class InvalidRangeError(ValueError):
    """Raised when a requested date range is empty by construction (start after end)."""


@dataclass(frozen=True)
class CsvExport:
    filename: str
    text: str


def load_series(session: Session, series_id: str) -> tuple[Series, Indicator, Source]:
    series = session.get(Series, series_id)
    if series is None:
        raise NotFoundError(f"No series with ID {series_id!r}")
    source = session.get(Source, series.source_id)
    if source is None:  # pragma: no cover - prevented by the foreign key
        raise NotFoundError(f"No source with ID {series.source_id!r}")
    return series, series.indicator, source


def check_range(start: date | None, end: date | None) -> None:
    if start and end and start > end:
        raise InvalidRangeError("The start date must be on or before the end date.")


def check_transformation(series: Series, transformation: Transformation) -> None:
    if transformation not in available(series.unit):
        raise TransformationNotAvailableError(
            f"{series.name} is already in per cent, so it is shown as a level only."
        )


def view_text(
    series: Series, info: SeriesInfo, transformation: Transformation
) -> tuple[TransformationOption, ChartText, str | None]:
    """The label, chart text and derivation note for a series shown as `transformation`."""
    option = TransformationOption(id=transformation, label=label(transformation, series.frequency))
    if transformation is Transformation.LEVEL:
        return option, ChartText.for_series(info), None
    adjustment = series.seasonal_adjustment.lower()
    frequency = FREQUENCY_NAMES.get(series.frequency, series.frequency)
    text = ChartText(
        subtitle=f"{option.label}, %, {adjustment}, {frequency}",
        unit="%",
        value_title=option.label,
        source_line=f"{info.source_line} % change calculated by EconBrief.",
    )
    return option, text, CALCULATED_NOTE


def transformed_rows(
    session: Session,
    series: Series,
    transformation: Transformation,
    start: date | None,
    end: date | None,
) -> list[ObservationRow]:
    """A series' rows in [start, end], as its level or a % change."""

    def in_range(day: date) -> bool:
        return (start is None or day >= start) and (end is None or day <= end)

    labelled = label_frequency(series.id, series.frequency)
    if transformation is Transformation.LEVEL:
        return [
            ObservationRow(
                period_start=o.period_start,
                period_label=period_label(o.period_start, labelled),
                value=str(o.value),
                display_value=display_value(
                    o.value, published_decimals(series.id, o.value, o.decimals)
                ),
                release_tag=o.release_tag,
            )
            for o in current_observations(session, series.id, start, end)
        ]
    # The first period in the range compares with one before it, so use the full history.
    history = current_observations(session, series.id)
    return [
        ObservationRow(
            period_start=c.period_start,
            period_label=period_label(c.period_start, labelled),
            value=None if c.value is None else str(round_to(c.value, UNROUNDED_DECIMALS)),
            display_value="" if c.value is None else display_value(c.value, DISPLAY_DECIMALS),
            release_tag=c.release_tag,
            compared_release_tag=c.compared_release_tag,
        )
        for c in pct_changes(history, series.frequency, transformation)
        if in_range(c.period_start)
    ]


def get_observations(
    session: Session,
    series_id: str,
    start: date | None = None,
    end: date | None = None,
    transformation: Transformation = Transformation.LEVEL,
) -> SeriesObservations:
    """Values in [start, end], transformed as asked, with a chart of exactly those rows."""
    check_range(start, end)
    series, indicator, source = load_series(session, series_id)
    check_transformation(series, transformation)
    info = build_series_info(session, series, source)
    option, text, note = view_text(series, info, transformation)
    rows = transformed_rows(session, series, transformation, start, end)
    return SeriesObservations(
        series=info,
        indicator_id=indicator.id,
        indicator_name=indicator.name,
        start=start,
        end=end,
        transformation=option,
        unit=text.unit,
        subtitle=text.subtitle,
        note=note,
        observations=rows,
        chart=line_chart(
            info.name,
            text,
            rows,
            label_frequency(series.id, series.frequency),
            breaks_for(indicator.id, series.id),
        ),
    )


def observations_csv(
    session: Session,
    series_id: str,
    start: date | None = None,
    end: date | None = None,
    transformation: Transformation = Transformation.LEVEL,
) -> CsvExport:
    """The values in a range as CSV (Spec.md EXPL-3, EXPL-5)."""
    return csv_export(get_observations(session, series_id, start, end, transformation))


def csv_export(data: SeriesObservations) -> CsvExport:
    """A series' values as CSV, after a metadata header."""
    transformation, start, end = data.transformation.id, data.start, data.end
    level = transformation is Transformation.LEVEL
    s = data.series
    rows = data.observations
    covered = f"{rows[0].period_label} to {rows[-1].period_label}" if rows else "No observations"
    retrieved = s.last_retrieved_at.isoformat() if s.last_retrieved_at else "Not yet retrieved"
    header = [
        ["EconBrief data export"],
        ["Indicator", data.indicator_name],
        ["Series", s.name],
        ["Measure", s.measure],
        ["Transformation", data.transformation.label],
        ["Unit", data.unit],
        ["Seasonal adjustment", s.seasonal_adjustment],
        ["Frequency", FREQUENCY_NAMES.get(s.frequency, s.frequency).capitalize()],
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
        [
            "Values",
            "Value is rounded to the published precision. Unrounded value is as stored."
            if level
            else f"{CALCULATED_NOTE} Value is rounded to 1 decimal place; unrounded value to 6. "
            "A blank value means the comparison period has no observation.",
        ],
        [],
        ["Period", "Period start", "Value", "Unrounded value", "Release"]
        + ([] if level else ["Comparison release"]),
    ]
    out = io.StringIO()
    writer = csv.writer(out, lineterminator="\n")
    writer.writerows(header)
    for r in rows:
        line = [r.period_label, r.period_start.isoformat(), r.display_value, r.value or ""]
        line.append(r.release_tag)
        if not level:
            line.append(r.compared_release_tag or "")
        writer.writerow(line)
    parts = [
        s.id,
        "" if level else transformation.value,
        start.isoformat() if start else "",
        end.isoformat() if end else "",
    ]
    filename = "econbrief_" + "_".join(p for p in parts if p) + ".csv"
    return CsvExport(filename=filename, text=out.getvalue())
