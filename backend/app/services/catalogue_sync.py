"""Write the catalogue definitions into the database (insert or update)."""

from sqlalchemy.orm import Session

from app.models import Indicator, Series, Source, Theme
from app.services.catalogue_data import INDICATORS, SEARCH_KEYWORDS, SOURCES, THEMES


def sync_catalogue(session: Session) -> None:
    for s in SOURCES:
        session.merge(
            Source(
                id=s.id,
                name=s.name,
                base_url=s.base_url,
                licence=s.licence,
                attribution=s.attribution,
            )
        )
    for t in THEMES:
        session.merge(Theme(id=t.id, name=t.name, sort_order=t.sort_order))
    for order, ind in enumerate(INDICATORS, start=1):
        session.merge(
            Indicator(
                id=ind.id,
                theme_id=ind.theme_id,
                name=ind.name,
                description=ind.description,
                sort_order=order,
                keywords=", ".join(SEARCH_KEYWORDS.get(ind.id, ())),
            )
        )
        for sd in ind.series:
            session.merge(
                Series(
                    id=sd.id,
                    indicator_id=ind.id,
                    source_id=sd.source_id,
                    source_dataset=sd.dataset,
                    source_key=sd.key,
                    name=sd.name,
                    measure=sd.measure,
                    unit=sd.unit,
                    unit_multiplier=sd.unit_multiplier,
                    frequency=sd.frequency,
                    seasonal_adjustment=sd.seasonal_adjustment,
                    is_default=sd.is_default,
                    allow_gaps=sd.allow_gaps,
                )
            )
    session.flush()
