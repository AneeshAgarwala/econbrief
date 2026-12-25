"""The text that EconBrief fills in for a brief (Spec.md BRIEF-2, sections 1 to 4 and 8).

Every sentence is built from stored values and curated guidance. It states what was
published or calculated, and never says why (Brand.md §4).
"""

from datetime import date
from decimal import Decimal

from app.schemas.briefs import SectionId
from app.schemas.catalogue import Guidance, ObservationRow, SeriesObservations
from app.services.catalogue import FREQUENCY_NAMES
from app.services.charts import in_period, with_unit
from app.services.periods import MONTHS_PER_PERIOD, add_months
from app.services.transforms import DISPLAY_DECIMALS, round_to

PERIOD_NAMES = {"M": "month", "Q": "quarter"}


def generated_sections(
    data: SeriesObservations, history: list[ObservationRow], guidance: Guidance
) -> dict[SectionId, str]:
    """`history` is the same series and transformation up to the end of the range, so that the
    latest value can be compared with periods before the range starts."""
    return {
        SectionId.OVERVIEW: _overview(data, guidance),
        SectionId.LATEST: _latest(data, history),
        SectionId.TREND: _trend(data),
        SectionId.CONTEXT: _context(data, guidance),
        SectionId.SOURCES: _sources(data, guidance),
    }


def _paragraphs(*parts: str | None) -> str:
    return "\n\n".join(p for p in parts if p)


def _overview(data: SeriesObservations, guidance: Guidance) -> str:
    s = data.series
    return _paragraphs(
        guidance.definition,
        f"This brief shows {s.name}: {data.subtitle}. "
        f"Source: {s.source.name}, series {s.source_key}.",
        guidance.data_origin,
        data.note,
    )


def describe_change(now: ObservationRow, before: ObservationRow, unit: str) -> str:
    """How one value compares with an earlier one, e.g. '0.3 percentage points higher than'.

    Per cent values are compared in percentage points, between the values as displayed, so
    that a reader can check the sum. Indexes and levels are compared as a % change.
    """
    if unit.startswith("%"):
        change = Decimal(now.display_value) - Decimal(before.display_value)
        size = f"{abs(change)} percentage points"
    else:
        a, b = Decimal(now.value or 0), Decimal(before.value or 0)
        if b <= 0:  # a % change from zero or a negative value has no clear meaning
            return "higher than" if a > b else "lower than" if a < b else "the same as"
        change = round_to((a / b - 1) * 100, DISPLAY_DECIMALS)
        size = f"{abs(change)}%"
        if change == 0 and a != b:
            return "within 0.1% of"
    if change == 0:
        return "the same as"
    return f"{size} {'higher' if change > 0 else 'lower'} than"


def _latest(data: SeriesObservations, history: list[ObservationRow]) -> str:
    shown = [r for r in data.observations if r.value is not None]
    if not shown:
        return "There are no observations in the range shown."
    now = shown[-1]
    by_period: dict[date, ObservationRow] = {r.period_start: r for r in history}
    frequency = data.series.frequency
    sentences = [
        f"The latest value shown is {with_unit(now.display_value, data.unit)} "
        f"{in_period(now.period_label)}."
    ]
    for months, name in (
        (MONTHS_PER_PERIOD[frequency], f"the previous {PERIOD_NAMES[frequency]}"),
        (12, "a year earlier"),
    ):
        before = by_period.get(add_months(now.period_start, -months))
        if before is None or before.value is None:
            sentences.append(f"There is no value for {name} to compare it with.")
            continue
        sentences.append(
            f"This is {describe_change(now, before, data.unit)} {name} "
            f"({with_unit(before.display_value, data.unit)} {in_period(before.period_label)})."
        )
    return " ".join(sentences)


def _trend(data: SeriesObservations) -> str:
    shown = [r for r in data.observations if r.value is not None]
    if not shown:
        return "There are no observations in the range shown."
    first, last = data.observations[0], data.observations[-1]
    # Compared as displayed: digits beyond the published precision do not make one period
    # lower than another that shows the same figure.
    figures = [Decimal(r.display_value) for r in shown]

    def at(figure: Decimal) -> str:
        periods = [r for r, f in zip(shown, figures, strict=True) if f == figure]
        latest = periods[-1]
        when = latest.period_label
        if len(periods) > 1:
            when = f"in {len(periods)} periods, most recently {when}"
        return f"{with_unit(latest.display_value, data.unit)} ({when})"

    return (
        f"The chart covers {first.period_label} to {last.period_label}, "
        f"{FREQUENCY_NAMES.get(data.series.frequency, data.series.frequency)}. "
        f"Over this range the lowest value was {at(min(figures))} "
        f"and the highest was {at(max(figures))}."
    )


def _context(data: SeriesObservations, guidance: Guidance) -> str:
    rows = data.observations
    breaks = [
        f"- {b.period_label}: {b.label}. {b.note}"
        for b in guidance.breaks
        if data.series.id in b.series_ids
        and rows
        and rows[0].period_start < b.start <= rows[-1].period_start
    ]
    return _paragraphs(
        guidance.context,
        f"Release timing: {guidance.release_timing}",
        "Known breaks and changes in the range shown:\n\n" + "\n".join(breaks)
        if breaks
        else "EconBrief has not recorded any breaks in the range shown.",
        "This list may not be complete.",
    )


def _sources(data: SeriesObservations, guidance: Guidance) -> str:
    references = [
        f"- {r.publisher}, {r.title}. {r.url}"
        + (f" (archived copy: {r.archive_url})" if r.archive_url else "")
        for r in guidance.references
    ]
    source = data.series.source
    return _paragraphs(
        "Data:",
        f"- {data.series.citation}",
        "Methodology and context:",
        "\n".join(references),
        f"{source.attribution}. Licence: {source.licence}.",
    )
