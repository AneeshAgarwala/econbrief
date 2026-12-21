"""ORM models. Importing this package registers every table on `Base.metadata`."""

from app.models.catalogue import Indicator, Series, Source, Theme
from app.models.observations import IngestionRun, Observation, Release

__all__ = ["Indicator", "IngestionRun", "Observation", "Release", "Series", "Source", "Theme"]
