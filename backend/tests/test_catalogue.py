from collections import Counter

from sqlalchemy import func, select
from sqlalchemy.orm import Session, sessionmaker

from app.models import Indicator, Series
from app.services import catalogue_data as cat
from app.services.catalogue_sync import sync_catalogue


def test_catalogue_shape_matches_decisions() -> None:
    # PLAN.md D2: 20-30 indicators; D3: four themes.
    assert 20 <= len(cat.INDICATORS) <= 30
    assert {t.id for t in cat.THEMES} == {"inflation", "labour", "growth", "rates"}
    assert {i.theme_id for i in cat.INDICATORS} <= {t.id for t in cat.THEMES}


def test_ids_are_unique_and_each_indicator_has_one_default() -> None:
    series_ids = [s.id for _, s in cat.all_series()]
    assert len(series_ids) == len(set(series_ids))
    assert len({i.id for i in cat.INDICATORS}) == len(cat.INDICATORS)
    defaults = Counter(ind.id for ind, s in cat.all_series() if s.is_default)
    assert all(defaults[i.id] == 1 for i in cat.INDICATORS)


def test_series_definitions_are_consistent() -> None:
    for _, s in cat.all_series():
        assert s.frequency in {"M", "Q"}
        assert s.source_id in {cat.ABS, cat.RBA}
        if s.source_id == cat.ABS:
            assert s.key.endswith(f".{s.frequency}")


def test_sync_is_idempotent(factory: sessionmaker[Session]) -> None:
    for _ in range(2):
        with factory.begin() as session:
            sync_catalogue(session)
    with factory() as session:
        assert session.scalar(select(func.count()).select_from(Indicator)) == len(cat.INDICATORS)
        assert session.scalar(select(func.count()).select_from(Series)) == len(cat.all_series())
