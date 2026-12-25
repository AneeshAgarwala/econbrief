"""Excel export of a comparison (Spec.md COMP-6).

An About sheet with the provenance, one sheet per series at its own frequency and, only
when the frequencies match, a Combined sheet. Gaps stay blank: nothing is resampled.
"""

import io
from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.worksheet import Worksheet

from app.schemas.catalogue import ObservationRow
from app.schemas.comparisons import ComparisonMember, ComparisonObservations
from app.services.catalogue import FREQUENCY_NAMES
from app.services.tables import period_labels
from app.services.transforms import Transformation

BOLD = Font(bold=True)
DATE_FORMAT = "yyyy-mm-dd"

VALUES_NOTE = (
    "Value is rounded to the published precision, or to 1 decimal place for a calculated "
    "% change. Unrounded value is as stored, or to 6 decimal places for a calculated % change. "
    "Excel keeps 15 significant digits; the CSV download has the exact stored values."
)
GAPS_NOTE = "A blank value means there is no observation. Nothing is resampled or filled."


@dataclass(frozen=True)
class ExcelExport:
    filename: str
    content: bytes


def _number_format(display: str) -> str:
    """A cell format with as many decimals as the displayed value, e.g. '0.00'."""
    decimals = len(display.partition(".")[2])
    return f"0.{'0' * decimals}" if decimals else "0"


def _put_value(sheet: Worksheet, row: int, column: int, r: ObservationRow) -> None:
    if r.value is None:
        return
    cell = sheet.cell(row, column, Decimal(r.display_value))
    cell.number_format = _number_format(r.display_value)


def _put_period(sheet: Worksheet, row: int, label: str, start: date) -> None:
    sheet.cell(row, 1, label)
    sheet.cell(row, 2, start).number_format = DATE_FORMAT


def _header(sheet: Worksheet, row: int, titles: list[str]) -> None:
    for column, title in enumerate(titles, start=1):
        sheet.cell(row, column, title).font = BOLD
        letter = get_column_letter(column)
        sheet.column_dimensions[letter].width = max(16, min(len(title) + 2, 40))
    sheet.column_dimensions["A"].width = 26
    sheet.freeze_panes = f"A{row + 1}"


def _about_rows(m: ComparisonMember, rows: list[ObservationRow]) -> dict[str, str]:
    s = m.series
    covered = f"{rows[0].period_label} to {rows[-1].period_label}" if rows else "No observations"
    return {
        "Indicator": m.indicator_name,
        "Series": s.name,
        "Measure": s.measure,
        "Transformation": m.transformation.label,
        "Unit": m.unit,
        "Seasonal adjustment": s.seasonal_adjustment,
        "Frequency": FREQUENCY_NAMES.get(s.frequency, s.frequency).capitalize(),
        "Periods": covered,
        "Source": s.source.name,
        "Source dataset": s.source_dataset,
        "Series ID": s.source_key,
        "EconBrief series ID": s.id,
        "Source URL": s.source_url,
        "Latest retrieval (UTC)": s.last_retrieved_at.isoformat()
        if s.last_retrieved_at
        else "Not yet retrieved",
        "Latest release": s.release_tag or "",
        "Licence": s.source.licence,
        "Attribution": s.source.attribution,
    }


def _about(sheet: Worksheet, data: ComparisonObservations, context_note: str) -> None:
    sheet.column_dimensions["A"].width = 26
    sheet.cell(1, 1, "EconBrief comparison export").font = Font(bold=True, size=14)
    notes = list(dict.fromkeys(m.note for m in data.view.members if m.note))
    if data.view.frequency_note:
        notes.append(data.view.frequency_note)
    facts = [("Comparison", data.name), ("Shown as", data.view.label)]
    facts += [("Note", n) for n in [*notes, VALUES_NOTE, GAPS_NOTE, context_note]]
    row = 2
    for title, text in facts:
        sheet.cell(row, 1, title).font = BOLD
        sheet.cell(row, 2, text)
        row += 1
    row += 1
    for column, (m, obs) in enumerate(zip(data.view.members, data.members, strict=True), start=2):
        sheet.cell(row, column, m.label).font = BOLD
        letter = get_column_letter(column)
        sheet.column_dimensions[letter].width = 44
        for i, (title, text) in enumerate(_about_rows(m, obs.observations).items(), start=1):
            sheet.cell(row + i, 1, title).font = BOLD
            sheet.cell(row + i, column, text).alignment = Alignment(wrap_text=True, vertical="top")


def _series_sheet(sheet: Worksheet, m: ComparisonMember, rows: list[ObservationRow]) -> None:
    calculated = m.transformation.id is not Transformation.LEVEL
    sheet.cell(1, 1, m.label).font = BOLD
    sheet.cell(2, 1, m.subtitle)
    sheet.cell(3, 1, m.series.source_line)
    titles = ["Period", "Period start", f"Value ({m.unit})", "Unrounded value", "Release"]
    _header(sheet, 5, titles + (["Comparison release"] if calculated else []))
    for i, r in enumerate(rows, start=6):
        _put_period(sheet, i, r.period_label, r.period_start)
        _put_value(sheet, i, 3, r)
        if r.value is not None:
            sheet.cell(i, 4, Decimal(r.value))
        sheet.cell(i, 5, r.release_tag)
        if calculated:
            sheet.cell(i, 6, r.compared_release_tag)


def _combined_sheet(sheet: Worksheet, data: ComparisonObservations) -> None:
    members = data.view.members
    shown = [
        m.unit if m.transformation.id is Transformation.LEVEL else m.transformation.label
        for m in members
    ]
    titles = [f"{m.label} ({text})" for m, text in zip(members, shown, strict=True)]
    _header(sheet, 1, ["Period", "Period start", *titles])
    labels = period_labels([m.observations for m in data.members])
    starts = sorted({r.period_start for m in data.members for r in m.observations})
    row_of = {start: i for i, start in enumerate(starts, start=2)}
    for start, row in row_of.items():
        _put_period(sheet, row, labels[start], start)
    for column, m in enumerate(data.members, start=3):
        for r in m.observations:
            _put_value(sheet, row_of[r.period_start], column, r)


def comparison_workbook(data: ComparisonObservations, context_note: str) -> ExcelExport:
    book = Workbook()
    book.remove(book.worksheets[0])
    _about(book.create_sheet("About"), data, context_note)
    if len({m.series.frequency for m in data.view.members}) == 1:
        _combined_sheet(book.create_sheet("Combined"), data)
    for m, obs in zip(data.view.members, data.members, strict=True):
        _series_sheet(book.create_sheet(m.label), m, obs.observations)
    out = io.BytesIO()
    book.save(out)
    parts = [
        data.view.id,
        data.start.isoformat() if data.start else "",
        data.end.isoformat() if data.end else "",
    ]
    filename = "econbrief_comparison_" + "_".join(p for p in parts if p) + ".xlsx"
    return ExcelExport(filename=filename, content=out.getvalue())
