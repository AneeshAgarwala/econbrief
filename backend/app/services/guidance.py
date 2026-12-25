"""Building the guidance shown with an indicator or comparison (Spec.md GUID-1 to GUID-4)."""

from app.schemas.catalogue import Guidance, Reference, SeriesBreak
from app.services.guidance_data import GUIDANCE, REFERENCES
from app.services.periods import period_label


def build_references(keys: tuple[str, ...]) -> list[Reference]:
    return [
        Reference(title=r.title, publisher=r.publisher, url=r.url, archive_url=r.archive_url)
        for r in (REFERENCES[k] for k in keys)
    ]


def build_guidance(indicator_id: str, frequencies: dict[str, str]) -> Guidance:
    """An indicator's guidance. `frequencies` maps each of its series IDs to "M" or "Q"."""
    g = GUIDANCE[indicator_id]
    return Guidance(
        definition=g.definition,
        release_timing=g.release_timing,
        data_origin=g.data_origin,
        context=g.context,
        breaks=[
            SeriesBreak(
                start=b.start,
                period_label=period_label(b.start, frequencies[b.series_ids[0]]),
                label=b.label,
                note=b.note,
                series_ids=list(b.series_ids),
            )
            for b in g.breaks
        ],
        references=build_references(g.references),
        awaiting_review=g.reviewed_on is None,
    )
