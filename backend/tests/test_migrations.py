"""The migrations build the same database as the models, which the other tests use."""

import sqlite3
from pathlib import Path

import pytest
from alembic.autogenerate import compare_metadata
from alembic.config import Config
from alembic.migration import MigrationContext

import app.models  # noqa: F401  (registers tables)
from alembic import command
from app.config import REPO_ROOT
from app.db import Base, make_engine


@pytest.fixture
def config(tmp_path: Path) -> Config:
    cfg = Config()  # without the .ini file, whose logging settings would affect other tests
    cfg.set_main_option("script_location", str(REPO_ROOT / "backend" / "alembic"))
    cfg.set_main_option("sqlalchemy.url", f"sqlite:///{(tmp_path / 'm.db').as_posix()}")
    return cfg


def test_migrations_match_the_models(config: Config) -> None:
    command.upgrade(config, "head")

    engine = make_engine(config.get_main_option("sqlalchemy.url"))
    with engine.connect() as connection:
        context = MigrationContext.configure(connection, opts={"compare_type": True})
        assert compare_metadata(context, Base.metadata) == []
    engine.dispose()


def test_check_times_are_taken_from_full_successful_runs(config: Config, tmp_path: Path) -> None:
    command.upgrade(config, "a7e97af2f952")
    db = sqlite3.connect(tmp_path / "m.db")
    db.executescript(
        """
        INSERT INTO source VALUES ('S', 'S', 'u', 'l', 'a');
        INSERT INTO theme VALUES ('t', 'T', 1);
        INSERT INTO indicator (id, theme_id, name, description, sort_order)
            VALUES ('i', 't', 'I', 'd', 1);
        INSERT INTO series (id, indicator_id, source_id, source_dataset, source_key, name,
            measure, unit, unit_multiplier, frequency, seasonal_adjustment, is_default, allow_gaps)
            VALUES ('s', 'i', 'S', 'd', 'k', 'n', 'm', '%', 0, 'M', 'Original', 1, 0);
        INSERT INTO ingestion_run (started_at, status, series_attempted, series_failed,
            rows_added, rows_revised, errors)
            VALUES ('2026-12-21 12:00:00', 'success', 1, 0, 0, 0, ''),
                   ('2026-12-24 12:00:00', 'failed', 1, 1, 0, 0, 'x');
        """
    )
    db.close()
    command.upgrade(config, "head")

    db = sqlite3.connect(tmp_path / "m.db")
    assert db.execute("SELECT last_checked_at FROM series").fetchone() == ("2026-12-21 12:00:00",)
    db.close()
