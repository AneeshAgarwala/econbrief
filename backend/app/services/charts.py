"""Vega-Lite chart specs, following the chart conventions in Brand.md §6.

The same spec is rendered in the browser (react-vega) and, from Phase 4, in exports
(vl-convert), so a chart looks the same everywhere.
"""

from dataclasses import dataclass
from typing import Any

from app.schemas.catalogue import ObservationRow, SeriesInfo

VEGA_LITE_SCHEMA = "https://vega.github.io/schema/vega-lite/v6.json"

# Until there is a palette (Brand.md §7): one highlight colour, neutral greys for context.
HIGHLIGHT = "#1d4e89"
TEXT_MUTED = "#52525b"
GRID = "#e4e4e7"

PLOT_HEIGHT = 320
# Pixels below the plot area for the source line: clears the axis labels.
SOURCE_LINE_OFFSET = 36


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


def alt_text(title: str, text: ChartText, rows: list[ObservationRow]) -> str:
    """A plain description of what the chart shows, with no interpretation."""
    shown = [row for row in rows if row.value is not None]
    if not shown:
        return f"Chart of {title} ({text.subtitle}). There are no observations to show."
    first, last = shown[0], shown[-1]
    gaps = len(rows) - len(shown)
    gap_note = (
        f" {gaps} {'period has' if gaps == 1 else 'periods have'} no value and "
        f"{'is' if gaps == 1 else 'are'} left as a gap."
        if gaps
        else ""
    )
    return (
        f"Line chart of {title} ({text.subtitle}), from {first.period_label} "
        f"to {last.period_label}. The latest value is {last.display_value} {text.unit} "
        f"in {last.period_label}.{gap_note}"
    )


def line_chart(title: str, text: ChartText, rows: list[ObservationRow]) -> dict[str, Any]:
    """A single-series line chart with hover tooltips and a source line.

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
    x = {
        "field": "date",
        "type": "temporal",
        "scale": {"type": "utc"},
        "title": None,
    }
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
            "params": [
                {
                    "name": "hover",
                    "select": {
                        "type": "point",
                        "encodings": ["x"],
                        "on": "pointerover",
                        "nearest": True,
                        "clear": "pointerout",
                    },
                }
            ],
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
        layers.insert(
            0,
            {
                "data": {"values": [{"zero": 0}]},
                "mark": {"type": "rule", "color": "#a1a1aa", "strokeWidth": 1},
                "encoding": {"y": {"field": "zero", "type": "quantitative"}},
            },
        )
    layers.append(
        {
            "data": {"values": [{}]},
            "mark": {
                "type": "text",
                "text": text.source_line,
                "align": "left",
                "baseline": "top",
                "color": TEXT_MUTED,
                "fontSize": 11,
            },
            "encoding": {
                "x": {"value": 0},
                "y": {"value": PLOT_HEIGHT + SOURCE_LINE_OFFSET},
            },
        }
    )
    return {
        "$schema": VEGA_LITE_SCHEMA,
        "description": alt_text(title, text, rows),
        "title": {"text": title, "subtitle": text.subtitle, "anchor": "start"},
        "width": "container",
        "height": PLOT_HEIGHT,
        "autosize": {"type": "fit-x", "contains": "padding"},
        "data": {"values": data},
        "layer": layers,
        "config": {
            "view": {"stroke": None},
            "axis": {
                "labelColor": TEXT_MUTED,
                "titleColor": TEXT_MUTED,
                "gridColor": GRID,
                "domainColor": "#a1a1aa",
            },
            "title": {"subtitleColor": TEXT_MUTED, "fontSize": 16, "subtitleFontSize": 12},
        },
    }
