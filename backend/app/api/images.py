"""Sending one of a view's charts as an image file."""

from typing import Any

from fastapi import HTTPException, Response

from app.services.chart_export import MEDIA_TYPES, ChartFormat, render_chart


def chart_response(
    charts: list[dict[str, Any]], part: int, fmt: ChartFormat, name: str
) -> Response:
    """Chart number `part` of a view that may have several."""
    if part > len(charts):
        raise HTTPException(status_code=404, detail=f"There is no chart {part}.")
    filename = f"econbrief_{name}{'' if part == 1 else f'_{part}'}.{fmt}"
    return Response(
        content=render_chart(charts[part - 1], fmt),
        media_type=MEDIA_TYPES[fmt],
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
