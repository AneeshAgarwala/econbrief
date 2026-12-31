"""Vega-Lite chart specs, following the chart conventions in Brand.md §6.

The same spec is rendered in the browser (react-vega) and, from Phase 4, in exports
(vl-convert). A spec is complete on its own, for exports. In the browser, the title, the
source layer (SOURCE_LAYER) and, on narrow screens, the direct labels (LABEL_LAYER) are taken
out of the spec and shown as text that wraps, as Vega would shrink the plot to fit them.
"""

import textwrap
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from itertools import pairwise
from typing import Any

from app.schemas.catalogue import ObservationRow, SeriesInfo
from app.schemas.comparisons import ComparisonView, MemberObservations
from app.services.catalogue_data import label_frequency
from app.services.comparisons_data import Axes
from app.services.guidance_data import BreakDef
from app.services.periods import MONTHS_PER_PERIOD, add_months, period_label

VEGA_LITE_SCHEMA = "https://vega.github.io/schema/vega-lite/v6.json"

# The colours of the interface (Brand.md §7, frontend/src/app/globals.css).
HIGHLIGHT = "#566317"
TEXT = "#20260f"
TEXT_MUTED = "#575d43"
GRID = "#e3e6d2"
RULE = "#a0a589"

PLOT_HEIGHT = 320
# Pixels below the plot area for the source line: clears the axis labels.
SOURCE_LINE_OFFSET = 36

# Layer names that the frontend relies on (SeriesChart.tsx).
SOURCE_LAYER = "source"
LABEL_LAYER = "label"


def with_unit(value: str, unit: str) -> str:
    """A displayed value with its unit, e.g. '4.8%' or '$720,867 million'."""
    grouped = f"{Decimal(value):,}"
    if unit.startswith("%"):
        return f"{grouped}{unit}"
    if unit.startswith("$"):
        sign, digits = ("-", grouped[1:]) if grouped.startswith("-") else ("", grouped)
        return f"{sign}${digits}{unit[1:]}"
    if unit.endswith(" ('000)"):
        return f"{grouped} thousand {unit.removesuffix(" ('000)")}"
    return grouped if unit == "index" else f"{grouped} {unit}"


@dataclass(frozen=True)
class ChartText:
    """The labels of a chart: they change with the transformation shown (Spec.md EXPL-5)."""

    subtitle: str
    unit: str
    value_title: str  # tooltip label of the value, without the unit
    source_line: str

    @classmethod
    def for_series(cls, series: SeriesInfo) -> ChartText:
        return cls(series.subtitle, series.unit, series.measure, series.source_line)


X_ENCODING: dict[str, Any] = {
    "field": "date",
    "type": "temporal",
    "scale": {"type": "utc"},
    "title": None,
    # Few enough dates that a long range is marked in years, not months without a year.
    "axis": {"tickCount": 8},
}

ZERO_RULE: dict[str, Any] = {
    "data": {"values": [{"zero": 0}]},
    "mark": {"type": "rule", "color": RULE, "strokeWidth": 1},
    "encoding": {"y": {"field": "zero", "type": "quantitative"}},
}

CONFIG: dict[str, Any] = {
    "view": {"stroke": None},
    "axis": {
        "labelColor": TEXT_MUTED,
        "titleColor": TEXT_MUTED,
        "gridColor": GRID,
        "domainColor": RULE,
        "tickColor": RULE,
    },
    "axisX": {"grid": False},
    "title": {"color": TEXT, "subtitleColor": TEXT_MUTED, "fontSize": 16, "subtitleFontSize": 12},
}

HOVER_PARAM: dict[str, Any] = {
    "name": "hover",
    "select": {
        "type": "point",
        "encodings": ["x"],
        "on": "pointerover",
        "nearest": True,
        "clear": "pointerout",
    },
}


def _missing_periods(rows: list[ObservationRow], frequency: str) -> list[date]:
    """Periods with no row between the first and last ones, e.g. while a survey was suspended.

    Each is charted as a null, so that the line breaks and is not drawn across the gap.
    """
    step = MONTHS_PER_PERIOD[frequency]
    out = []
    for before, after in pairwise(r.period_start for r in rows):
        day = add_months(before, step)
        while day < after:
            out.append(day)
            day = add_months(day, step)
    return out


def _break_layers(breaks: list[tuple[int, BreakDef]]) -> list[dict[str, Any]]:
    """A dashed line with a number at the first period of each break (Spec.md EXPL-6)."""
    if not breaks:
        return []
    values = [
        {"date": b.start.isoformat(), "number": str(n), "label": b.label, "note": b.note}
        for n, b in breaks
    ]
    tooltip = [{"field": "label", "title": "Break"}, {"field": "note", "title": "Note"}]
    return [
        {
            "data": {"values": values},
            "mark": {
                "type": "rule",
                "color": TEXT_MUTED,
                "strokeDash": [3, 3],
                "strokeWidth": 1,
            },
            "encoding": {"x": X_ENCODING, "tooltip": tooltip},
        },
        *(
            {
                "data": {"values": [value]},
                "mark": {
                    "type": "text",
                    "align": "left",
                    "baseline": "top",
                    "dx": 3,
                    "fontSize": 11,
                    "fontWeight": "bold",
                    "color": TEXT_MUTED,
                },
                "encoding": {
                    "x": X_ENCODING,
                    # Alternate heights, so that close breaks do not read as one number.
                    "y": {"value": 12 * (i % 2)},
                    "text": {"field": "number"},
                    "tooltip": tooltip,
                },
            }
            for i, value in enumerate(values)
        ),
    ]


def _source_layer(lines: list[str]) -> dict[str, Any]:
    """The source line(s), bottom left, below the axis labels (Brand.md §6)."""
    return {
        "name": SOURCE_LAYER,
        "data": {"values": [{}]},
        "mark": {
            "type": "text",
            "text": lines[0] if len(lines) == 1 else lines,
            "align": "left",
            "baseline": "top",
            "color": TEXT_MUTED,
            "fontSize": 11,
            "lineHeight": 15,
        },
        "encoding": {
            "x": {"value": 0},
            "y": {"value": PLOT_HEIGHT + SOURCE_LINE_OFFSET},
        },
    }


def alt_text(
    title: str, text: ChartText, rows: list[ObservationRow], missing: int = 0, breaks: str = ""
) -> str:
    """A plain description of what the chart shows, with no interpretation."""
    shown = [row for row in rows if row.value is not None]
    if not shown:
        return f"Chart of {title} ({text.subtitle}). There are no observations to show."
    first, last = shown[0], shown[-1]
    gaps = len(rows) - len(shown) + missing
    gap_note = (
        f" {gaps} {'period has' if gaps == 1 else 'periods have'} no value and "
        f"{'is' if gaps == 1 else 'are'} left as a gap."
        if gaps
        else ""
    )
    return (
        f"Line chart of {title} ({text.subtitle}), from {first.period_label} "
        f"to {last.period_label}. The latest value is {with_unit(last.display_value, text.unit)} "
        f"{in_period(last.period_label)}.{gap_note}{breaks}"
    )


def in_period(period: str) -> str:
    """'in March 2026' or 'in the September quarter 2026'."""
    return f"in the {period}" if " quarter " in period else f"in {period}"


def headline(name: str, unit: str, rows: list[ObservationRow]) -> str:
    """A factual title: the latest value shown (Brand.md §6)."""
    last = next((r for r in reversed(rows) if r.value is not None), None)
    if last is None:
        return name
    return f"{name}: {with_unit(last.display_value, unit)} {in_period(last.period_label)}"


def line_chart(
    title: str,
    text: ChartText,
    rows: list[ObservationRow],
    frequency: str,
    breaks: list[BreakDef] | None = None,
) -> dict[str, Any]:
    """A single-series line chart with hover tooltips and a source line.

    Known breaks within the range are marked with a number, listed below the source line.

    Plotted values are floats because Vega needs numbers. Tooltips and tables show the
    exact published text (`display_value`), so no displayed figure is rounded by the chart.
    A period with no value (null) breaks the line rather than being bridged.
    """
    data = [
        {
            "date": row.period_start.isoformat(),
            "value": None if row.value is None else float(row.value),
            "display": row.display_value,
            "period": row.period_label,
        }
        for row in rows
    ]
    missing = _missing_periods(rows, frequency)
    data += [
        {
            "date": day.isoformat(),
            "value": None,
            "display": "",
            "period": period_label(day, frequency),
        }
        for day in missing
    ]
    data.sort(key=lambda d: str(d["date"]))
    first, last = (rows[0].period_start, rows[-1].period_start) if rows else (None, None)
    marked = list(
        enumerate((b for b in breaks or [] if first and last and first < b.start <= last), start=1)
    )
    listed = [f"{n}. {period_label(b.start, frequency)}: {b.label}." for n, b in marked]
    breaks_text = f" Marked breaks: {' '.join(listed)}" if listed else ""
    x = X_ENCODING
    y = {
        "field": "value",
        "type": "quantitative",
        "title": text.unit,
        # A non-zero baseline is allowed for line charts when the axis shows it (Brand.md §6).
        "scale": {"zero": False},
    }
    layers: list[dict[str, Any]] = [
        {
            "mark": {
                "type": "line",
                "color": HIGHLIGHT,
                "strokeWidth": 2,
                # Break the line at a null value instead of joining across it.
                "invalid": "break-paths-show-domains",
            },
            "encoding": {"x": x, "y": y},
        },
        {
            "params": [HOVER_PARAM],
            "mark": {"type": "point", "filled": True, "color": HIGHLIGHT, "size": 60},
            "encoding": {
                "x": x,
                "y": y,
                "opacity": {
                    "condition": {"param": "hover", "empty": False, "value": 1},
                    "value": 0,
                },
                "tooltip": [
                    {"field": "period", "title": "Period"},
                    {"field": "display", "title": f"{text.value_title} ({text.unit})"},
                ],
            },
        },
    ]
    values = [float(row.value) for row in rows if row.value is not None]
    if values and min(values) < 0 < max(values):
        layers.insert(0, ZERO_RULE)
    layers += _break_layers(marked)
    layers.append(_source_layer([text.source_line, *listed]))
    return {
        "$schema": VEGA_LITE_SCHEMA,
        "description": alt_text(title, text, rows, len(missing), breaks_text),
        "title": {
            "text": headline(title, text.unit, rows),
            "subtitle": text.subtitle,
            "anchor": "start",
        },
        "width": "container",
        "height": PLOT_HEIGHT,
        "autosize": {"type": "fit-x", "contains": "padding"},
        "data": {"values": data},
        "layer": layers,
        "config": CONFIG,
    }


# Comparison lines: the first series in the highlight colour, the others in greys. Each
# line also has its own dash pattern, so colour is never the only difference (Brand.md §6).
LINE_COLOURS = (HIGHLIGHT, TEXT_MUTED, "#83896b", TEXT)
LINE_DASHES: tuple[list[int], ...] = ([], [6, 3], [2, 2], [8, 3, 2, 3])
LABEL_FONT_SIZE = 11
LABEL_GAP_PX = 14  # minimum vertical gap between direct labels
SUBTITLE_WRAP = 90  # characters per subtitle line, so a warning fits a narrow chart


def _style(index: int) -> tuple[str, list[int]]:
    return LINE_COLOURS[index % len(LINE_COLOURS)], LINE_DASHES[index % len(LINE_DASHES)]


def _label_offsets(ends: list[float], low: float, high: float) -> list[float]:
    """Pixel offsets that keep direct labels at least LABEL_GAP_PX apart.

    Positions are estimated from the data range, which is close to the axis range.
    """
    span = (high - low) or 1.0
    pixels = [PLOT_HEIGHT * (high - v) / span for v in ends]  # y grows downwards
    order = sorted(range(len(ends)), key=lambda i: pixels[i])
    placed = list(pixels)
    for previous, current in pairwise(order):
        placed[current] = max(placed[current], placed[previous] + LABEL_GAP_PX)
    return [placed[i] - pixels[i] for i in range(len(ends))]


def comparison_alt_text(title: str, view: ComparisonView, members: list[MemberObservations]) -> str:
    parts = []
    latest = []
    for m, data in zip(view.members, members, strict=True):
        shown = [r for r in data.observations if r.value is not None]
        parts.append(f"{m.label} ({m.subtitle})")
        if shown:
            last = shown[-1]
            latest.append(
                f"{m.label} {with_unit(last.display_value, m.unit)} {in_period(last.period_label)}"
            )
    if not latest:
        return f"Chart of {title}. There are no observations to show."
    axes = " on two separate axes" if view.axes is Axes.DUAL else ""
    listed = f"{', '.join(parts[:-1])} and {parts[-1]}" if len(parts) > 1 else parts[0]
    return f"Line chart comparing {listed}{axes}. Latest values: {'; '.join(latest)}."


def comparison_charts(
    title: str, view: ComparisonView, members: list[MemberObservations]
) -> list[dict[str, Any]]:
    """The comparison as one chart, or several when there are more series than line styles.

    Split charts have the same axes, so that their lines can still be compared.
    """
    size = len(LINE_DASHES)
    if len(members) <= size:
        return [comparison_chart(title, view, members)]
    values = [float(r.value) for m in members for r in m.observations if r.value is not None]
    dates = [r.period_start.isoformat() for m in members for r in m.observations]
    domains = ([min(dates), max(dates)], [min(values), max(values)]) if values else None
    parts = [slice(i, i + size) for i in range(0, len(members), size)]
    return [
        comparison_chart(
            f"{title} (chart {n} of {len(parts)})",
            view.model_copy(update={"members": view.members[part]}),
            members[part],
            domains,
        )
        for n, part in enumerate(parts, start=1)
    ]


def comparison_chart(
    title: str,
    view: ComparisonView,
    members: list[MemberObservations],
    domains: tuple[list[str], list[float]] | None = None,
) -> dict[str, Any]:
    """Up to four series, each at its own frequency (Spec.md COMP-2).

    Shared axis: lines are labelled directly at their last value. Two axes (COMP-3): each
    axis title names its series in the series' colour, and the subtitle carries a warning.
    """
    dual = view.axes is Axes.DUAL
    data: list[dict[str, Any]] = []
    for m, rows in zip(view.members, members, strict=True):
        data += [
            {
                "series": m.label,
                "date": r.period_start.isoformat(),
                "value": None if r.value is None else float(r.value),
                "display": "No value" if r.value is None else with_unit(r.display_value, m.unit),
                "period": r.period_label,
            }
            for r in rows.observations
        ]
        data += [
            {
                "series": m.label,
                "date": day.isoformat(),
                "value": None,
                "display": "No value",
                "period": period_label(day, label_frequency(m.series.id, m.series.frequency)),
            }
            for day in _missing_periods(rows.observations, m.series.frequency)
        ]
    data.sort(key=lambda d: str(d["date"]))  # stable: series keep their order within a date
    values = [d["value"] for d in data if d["value"] is not None]

    layers: list[dict[str, Any]] = []
    if not dual and values and min(values) < 0 < max(values):
        layers.append(ZERO_RULE)
    if domains:
        # An invisible mark at the first and last dates of the whole comparison.
        layers.append(
            {
                "data": {"values": [{"date": day} for day in domains[0]]},
                "mark": {"type": "rule", "opacity": 0},
                "encoding": {"x": X_ENCODING},
            }
        )
    tooltip = [
        {"field": "series", "title": "Series"},
        {"field": "period", "title": "Period"},
        {"field": "display", "title": "Value"},
    ]
    units = {m.unit for m in view.members}
    # A shared axis holds % and % p.a. together (both per cent), so its title is "%".
    shared_title = units.pop() if len(units) == 1 else "%"
    ends: list[tuple[int, dict[str, Any]]] = []
    for i, m in enumerate(view.members):
        colour, dash = _style(i)
        y: dict[str, Any] = {
            "field": "value",
            "type": "quantitative",
            "scale": {"zero": False} | ({"domain": domains[1], "nice": True} if domains else {}),
            # Identical titles on a shared axis merge into one.
            "title": f"{m.label} ({m.unit})" if dual else shared_title,
        }
        if dual:
            y["axis"] = {"orient": "left" if i == 0 else "right", "titleColor": colour}
        member_filter = {"filter": {"field": "series", "equal": m.label}}
        line = {
            "transform": [member_filter],
            "mark": {
                "type": "line",
                "color": colour,
                "strokeDash": dash,
                "strokeWidth": 2,
                "invalid": "break-paths-show-domains",
            },
            "encoding": {"x": X_ENCODING, "y": y},
        }
        points = {
            "transform": [member_filter],
            "mark": {"type": "point", "filled": True, "color": colour, "size": 50},
            "encoding": {
                "x": X_ENCODING,
                "y": y,
                "opacity": {
                    "condition": {"param": "hover", "empty": False, "value": 1},
                    "value": 0,
                },
                "tooltip": tooltip,
            },
        }
        if i == 0:
            points["params"] = [HOVER_PARAM]
        # Each member's layers share one y scale; in a dual view the two members do not.
        layers.append({"layer": [line, points]} if dual else line)
        if not dual:
            layers.append(points)
        last = next(
            (d for d in reversed(data) if d["series"] == m.label and d["value"] is not None),
            None,
        )
        if last is not None:
            ends.append((i, last))

    if not dual and ends:
        offsets = _label_offsets([e["value"] for _, e in ends], min(values), max(values))
        # Labels start at the latest date of any series, so that a label of a series that
        # ends earlier (e.g. quarterly beside monthly) does not cover another line.
        latest = max(e["date"] for _, e in ends)
        for (i, end), offset in zip(ends, offsets, strict=True):
            colour, _ = _style(i)
            layers.append(
                {
                    "name": f"{LABEL_LAYER}-{i}",
                    "data": {"values": [{**end, "date": latest}]},
                    "mark": {
                        "type": "text",
                        "text": end["series"],
                        "align": "left",
                        "baseline": "middle",
                        "dx": 6,
                        "dy": offset,
                        "color": colour,
                        "fontSize": LABEL_FONT_SIZE,
                        "fontWeight": "bold" if i == 0 else "normal",
                    },
                    "encoding": {
                        "x": X_ENCODING,
                        "y": {"field": "value", "type": "quantitative"},
                    },
                }
            )

    sources = list(dict.fromkeys(m.series.source_line for m in view.members))
    if any(m.note for m in view.members):
        sources.append("% changes calculated by EconBrief from the published values.")
    layers.append(_source_layer(sources))

    subtitle = [f"{m.label}: {m.subtitle}" for m in view.members]
    if view.warning:
        subtitle += textwrap.wrap(f"Warning: {view.warning}", SUBTITLE_WRAP)
    spec: dict[str, Any] = {
        "$schema": VEGA_LITE_SCHEMA,
        "description": comparison_alt_text(title, view, members),
        "title": {"text": title, "subtitle": subtitle, "anchor": "start"},
        "width": "container",
        "height": PLOT_HEIGHT,
        "autosize": {"type": "fit-x", "contains": "padding"},
        "data": {"values": data},
        "layer": layers,
        "config": CONFIG,
    }
    if not dual:
        # Shown in place of the direct labels where there is no room for them.
        spec["usermeta"] = {
            "legend": [
                {"label": m.label, "colour": _style(i)[0], "dash": _style(i)[1]}
                for i, m in enumerate(view.members)
            ]
        }
    if dual:
        spec["resolve"] = {"scale": {"y": "independent"}}
    return spec
