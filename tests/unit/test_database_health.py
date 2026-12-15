"""Tests for /api/v1/database/health and the get_db dependency."""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.exc import OperationalError

from backend.app.db import database
from backend.app.db.database import get_db
from backend.app.main import app


def test_suite_never_uses_the_local_database():
    # tests/conftest.py replaces DATABASE_URL before the app is imported.
    assert database.engine.url.get_backend_name() == "sqlite"


def test_health_reports_connected(client):
    response = client.get("/api/v1/database/health")

    assert response.status_code == 200
    assert response.json() == {"database": "connected", "status": "healthy"}


class _UnavailableSession:
    def execute(self, *args, **kwargs):
        raise OperationalError("SELECT 1", {}, Exception("connection refused"))

    def close(self):
        pass


def test_health_when_database_is_unavailable_returns_500():
    # Records current behaviour, not desired behaviour: there is no handler,
    # so the error surfaces as a generic 500 (KI-002).
    def unavailable():
        yield _UnavailableSession()

    app.dependency_overrides[get_db] = unavailable
    try:
        with TestClient(app, raise_server_exceptions=False) as test_client:
            response = test_client.get("/api/v1/database/health")
    finally:
        app.dependency_overrides.pop(get_db, None)

    assert response.status_code == 500


class _RecordingSession:
    def __init__(self):
        self.closed = False

    def close(self):
        self.closed = True


def test_get_db_closes_the_session(monkeypatch):
    session = _RecordingSession()
    monkeypatch.setattr(database, "SessionLocal", lambda: session)

    generator = get_db()
    assert next(generator) is session
    with pytest.raises(StopIteration):
        next(generator)

    assert session.closed


def test_get_db_closes_the_session_when_the_request_fails(monkeypatch):
    session = _RecordingSession()
    monkeypatch.setattr(database, "SessionLocal", lambda: session)

    generator = get_db()
    next(generator)
    with pytest.raises(RuntimeError):
        generator.throw(RuntimeError("handler failed"))

    assert session.closed
