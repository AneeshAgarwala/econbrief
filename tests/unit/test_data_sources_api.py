"""Tests for /api/v1/sources/ (backend/app/api/data_sources.py).

Run against an isolated in-memory SQLite database (tests/conftest.py).
SQLite does not enforce VARCHAR lengths, so the oversize-name case (KI-003)
is not covered here.
"""

ABS = {"name": "ABS", "base_url": "https://data.api.abs.gov.au"}


def test_list_is_empty_initially(client):
    response = client.get("/api/v1/sources/")

    assert response.status_code == 200
    assert response.json() == []


def test_create_returns_201_and_the_stored_source(client):
    response = client.post("/api/v1/sources/", json=ABS)

    assert response.status_code == 201
    body = response.json()
    assert body["name"] == "ABS"
    assert isinstance(body["id"], int)
    # Pydantic HttpUrl normalisation adds a trailing slash to a bare host (KI-014).
    assert body["base_url"] == "https://data.api.abs.gov.au/"


def test_created_source_is_listed(client):
    client.post("/api/v1/sources/", json=ABS)
    client.post(
        "/api/v1/sources/",
        json={"name": "RBA", "base_url": "https://www.rba.gov.au/statistics"},
    )

    response = client.get("/api/v1/sources/")

    assert response.status_code == 200
    assert [s["name"] for s in response.json()] == ["ABS", "RBA"]


def test_duplicate_name_returns_409_and_keeps_the_original(client):
    first = client.post("/api/v1/sources/", json=ABS)

    duplicate = client.post(
        "/api/v1/sources/",
        json={"name": "ABS", "base_url": "https://example.org"},
    )

    assert duplicate.status_code == 409
    assert duplicate.json() == {
        "detail": "A data source with this name already exists."
    }
    sources = client.get("/api/v1/sources/").json()
    assert sources == [first.json()]


def test_session_is_usable_after_a_conflict(client):
    client.post("/api/v1/sources/", json=ABS)
    client.post("/api/v1/sources/", json=ABS)  # 409, rolled back

    response = client.post(
        "/api/v1/sources/",
        json={"name": "OECD", "base_url": "https://sdmx.oecd.org"},
    )

    assert response.status_code == 201


def test_invalid_url_returns_422(client):
    response = client.post(
        "/api/v1/sources/", json={"name": "ABS", "base_url": "not a url"}
    )

    assert response.status_code == 422
    assert client.get("/api/v1/sources/").json() == []


def test_missing_name_returns_422(client):
    response = client.post(
        "/api/v1/sources/", json={"base_url": "https://data.api.abs.gov.au"}
    )

    assert response.status_code == 422


def test_path_without_trailing_slash_redirects(client):
    # Documented behaviour (KI-015): the canonical path ends with a slash.
    response = client.get("/api/v1/sources", follow_redirects=False)

    assert response.status_code == 307
    assert response.headers["location"].endswith("/api/v1/sources/")
