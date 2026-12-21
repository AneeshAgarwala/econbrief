"""Vega-Lite chart specs, following the chart conventions in Brand.md §6.

The same spec is rendered in the browser (react-vega) and, from Phase 4, in exports
(vl-convert), so a chart looks the same everywhere.
"""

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


def alt_text(series: SeriesInfo, rows: list[ObservationRow]) -> str:
    """A plain description of what the chart shows, with no interpretation."""
    if not rows:
        return f"Chart of {series.name} ({series.subtitle}). There are no observations to show."
    first, last = rows[0], rows[-1]
    return (
        f"Line chart of {series.name} ({series.subtitle}), from {first.period_label} "
        f"to {last.period_label}. The latest value is {last.display_value} {series.unit} "
        f"in {last.period_label}."
    )


def line_chart(series: SeriesInfo, rows: list[ObservationRow]) -> dict[str, Any]:
    """A single-series line chart with hover tooltips and a source line.

    Plotted values are floats because Vega needs numbers. Tooltips and tables show the
    exact published text (`display_value`), so no displayed figure is rounded by the chart.
    """
    data = [
        {
            "date": row.period_start.isoformat(),
            "value": float(row.value),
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
        "title": series.unit,
        # A non-zero baseline is allowed for line charts when the axis shows it (Brand.md §6).
        "scale": {"zero": False},
    }
    layers: list[dict[str, Any]] = [
        {
            "mark": {"type": "line", "color": HIGHLIGHT, "strokeWidth": 2},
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
                    {"field": "display", "title": f"{series.measure} ({series.unit})"},
                ],
            },
        },
    ]
    values = [float(row.value) for row in rows]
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
                "text": series.source_line,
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
        "description": alt_text(series, rows),
        "title": {"text": series.name, "subtitle": series.subtitle, "anchor": "start"},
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
