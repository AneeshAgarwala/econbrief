"""Rendering a chart to an image file (Spec.md BRIEF-5).

The browser draws the same spec, so an exported chart looks like the one on screen, with its
title, subtitle and source line. Rendering happens on this machine, with no browser.
"""

from enum import StrEnum
from typing import Any

import vl_convert

WIDTH = 720  # pixels; exports have no container to fill
PNG_SCALE = 2  # sharp in print and on high-density screens
VEGA_LITE_VERSION = "6.4"


class ChartFormat(StrEnum):
    PNG = "png"
    SVG = "svg"


MEDIA_TYPES = {ChartFormat.PNG: "image/png", ChartFormat.SVG: "image/svg+xml"}


def render_chart(spec: dict[str, Any], fmt: ChartFormat) -> bytes:
    """Draw a spec from charts.py as a PNG or SVG file."""
    fixed = {**spec, "width": WIDTH}
    # The specs hold their own data, so the renderer never needs to fetch anything.
    options: dict[str, Any] = {"vl_version": VEGA_LITE_VERSION, "allowed_base_urls": []}
    if fmt is ChartFormat.SVG:
        return str(vl_convert.vegalite_to_svg(fixed, **options)).encode("utf-8")
    return bytes(vl_convert.vegalite_to_png(fixed, scale=PNG_SCALE, **options))
