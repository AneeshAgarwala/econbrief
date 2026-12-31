"""What a view of a series measures, to decide what it can be compared with."""

from app.schemas.catalogue import SeriesObservations
from app.services.series_types import SeriesType, price_basis, series_type
from app.services.transforms import Transformation


def shown_kind(data: SeriesObservations) -> tuple[str, ...]:
    """What the values shown measure. Series of the same kind can share an axis, and their
    values for the same period can be compared directly."""
    s, transformation = data.series, data.transformation.id
    if transformation is Transformation.YEAR_EARLIER:
        return (SeriesType.ANNUAL_CHANGE, s.seasonal_adjustment)
    if transformation is Transformation.PREVIOUS_PERIOD:
        kind = SeriesType.QUARTERLY_CHANGE if s.frequency == "Q" else "monthly_change"
        return (kind, s.seasonal_adjustment)
    kind = series_type(s.unit, s.measure)
    if kind is SeriesType.LEVEL:
        return (kind, s.seasonal_adjustment, s.unit, price_basis(s.unit, s.measure) or "")
    return (kind, s.seasonal_adjustment)
