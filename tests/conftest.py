"""Shared pytest configuration.

The application module ``backend.app.db.database`` raises at import time when
``DATABASE_URL`` is unset (KI-001) and calls ``load_dotenv()``, which never
overrides a variable that is already set. Setting a test-only value here, before
any test module imports the app, means the suite never reads the developer's
``.env`` value and never connects to PostgreSQL.

Database-backed tests use an isolated in-memory SQLite database per test (see
the ``db_engine`` and ``client`` fixtures). Limitations of this approach are
documented in docs/11_TESTING.md.
"""

import os

# Must run before ``backend.app`` is imported anywhere. In-memory SQLite: the
# module-level engine is created lazily and is never used by the tests.
os.environ["DATABASE_URL"] = "sqlite+pysqlite:///:memory:"

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import create_engine  # noqa: E402
from sqlalchemy.orm import sessionmaker  # noqa: E402
from sqlalchemy.pool import StaticPool  # noqa: E402

import backend.app.models  # noqa: E402,F401  (registers all tables on Base.metadata)
from backend.app.db.database import Base, get_db  # noqa: E402
from backend.app.main import app  # noqa: E402


@pytest.fixture
def db_engine():
    """A fresh in-memory SQLite database with all tables, per test."""
    engine = create_engine(
        "sqlite+pysqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,  # one shared connection, so every session sees the same memory DB
    )
    Base.metadata.create_all(engine)
    yield engine
    engine.dispose()


@pytest.fixture
def client(db_engine):
    """A TestClient whose ``get_db`` dependency uses the per-test SQLite database."""
    TestingSession = sessionmaker(bind=db_engine, autoflush=False, autocommit=False)

    def override_get_db():
        db = TestingSession()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    try:
        with TestClient(app) as test_client:
            yield test_client
    finally:
        app.dependency_overrides.pop(get_db, None)
