# 05 — API Design

Related: [03 Architecture](03_ARCHITECTURE.md) · [04 Database](04_DATABASE.md) · [09 Features](09_FEATURES.md) · [14 Known issues](14_KNOWN_ISSUES.md)

> Status tags are defined in [00_OVERVIEW](00_OVERVIEW.md#status-legend). Behaviour marked **verified** was observed on 2026-12-13 using FastAPI's `TestClient` and a running `uvicorn` against the local database. It is not an assumption.

## 1. Conventions (as implemented)

| Aspect | Current convention |
|---|---|
| Base path | `/api/v1/<area>` for feature routers. `/` and `/health` sit at the root |
| Format | JSON |
| API version string | `0.2.0` (`FastAPI(version=...)` in `main.py`) |
| Interactive docs | `/docs` (Swagger UI), `/redoc`, `/openapi.json` (FastAPI defaults; `/docs` verified 200) |
| Auth | **None**. Every endpoint is public ([KI-020](14_KNOWN_ISSUES.md#ki-020)) |
| Errors | FastAPI default `{"detail": ...}`. 422 for validation errors. Unhandled exceptions return plain-text `Internal Server Error` with status 500 |
| Trailing slash | `/api/v1/sources/` is the canonical path. `/api/v1/sources` returns **307** redirect (verified) |
| Pagination, filtering, rate limiting, CORS | None |

## 2. Endpoint inventory

These are the actual OpenAPI paths (from `app.openapi()`, verified):

| Method | Path | Status | Handler |
|---|---|---|---|
| GET | `/` | `IMPLEMENTED · COMMITTED` | `main.home` |
| GET | `/health` | `IMPLEMENTED · COMMITTED` | `main.health_check` |
| GET | `/api/v1/abs/data/{dataflow}/{data_key}` | `IMPLEMENTED · COMMITTED` | `api/abs.py: get_abs_data` |
| GET | `/api/v1/database/health` | `IMPLEMENTED · UNCOMMITTED` | `api/database.py: database_health` |
| POST | `/api/v1/sources/` | `IMPLEMENTED · UNCOMMITTED` | `api/data_sources.py: create_data_source` |
| GET | `/api/v1/sources/` | `IMPLEMENTED · UNCOMMITTED` | `api/data_sources.py: get_data_sources` |

---

### `GET /`
Response `200`: `{"message": "Welcome to EconBrief"}`

### `GET /health`
Liveness only. It does **not** check the database.
Response `200`: `{"status": "healthy"}` (verified; covered by `tests/unit/test_health.py`).

---

### `GET /api/v1/abs/data/{dataflow}/{data_key}`
This is a thin proxy over `https://data.api.abs.gov.au/rest/data/{dataflow}/{data_key}`.

| Parameter | In | Required | Notes |
|---|---|---|---|
| `dataflow` | path | yes | ABS dataflow id, e.g. `ABS,RES_DWELL` |
| `data_key` | path | yes | SDMX key, e.g. `1.1+1GSYD+1RNSW.Q` |
| `start_period` | query | yes | Passed as `startPeriod`, e.g. `2020-Q1`. Not validated |
| `end_period` | query | yes | Passed as `endPeriod`. Not validated |

The upstream request adds `format=jsondata` and `Accept: application/vnd.sdmx.data+json`, with a 20 s timeout.

| Status | When |
|---|---|
| 200 | `{"source": "Australian Bureau of Statistics", "dataflow": "<dataflow>", "data": <raw SDMX-JSON>}` |
| 422 | Missing `start_period`/`end_period` (verified) |
| 502 | Upstream non-2xx (`"The ABS API returned HTTP <code>."`), connection failure, or invalid JSON |
| 504 | Upstream timeout (`"The ABS API request timed out."`) |

Example:
```
GET /api/v1/abs/data/ABS,RES_DWELL/1.1+1GSYD+1RNSW.Q?start_period=2020-Q1&end_period=2020-Q2
```
Limitations: the payload is untransformed, and there is no caching, no retries, and no forwarding of upstream error bodies ([KI-016](14_KNOWN_ISSUES.md#ki-016)). The 200, 502 and 504 paths are covered by unit tests at the **service** layer only. No route-level test exists ([11](11_TESTING.md)).

---

### `GET /api/v1/database/health`: `IMPLEMENTED · UNCOMMITTED`
Runs `SELECT 1` through a session.

| Status | When |
|---|---|
| 200 | `{"database": "connected", "status": "healthy"}` (verified with local Postgres up) |
| 500 | DB unreachable. Unhandled exception, plain-text body (verified) ([KI-002](14_KNOWN_ISSUES.md#ki-002)) |

---

### `POST /api/v1/sources/`: `IMPLEMENTED · UNCOMMITTED`
Request body (`DataSourceCreate`):
```json
{ "name": "Australian Bureau of Statistics", "base_url": "https://data.api.abs.gov.au/rest" }
```
- `base_url` is validated as a Pydantic `HttpUrl` and stored as `str(HttpUrl)`. A bare host gains a trailing slash (`https://data.api.abs.gov.au` → `https://data.api.abs.gov.au/`, verified) ([KI-014](14_KNOWN_ISSUES.md#ki-014)).

| Status | When |
|---|---|
| 201 | `DataSourceResponse`: `{"id": int, "name": str, "base_url": str}` |
| 409 | Name already exists (`IntegrityError` → `"A data source with this name already exists."`) |
| 422 | Body fails validation (e.g. invalid URL) |
| 500 | `name` > 100 chars or `base_url` > 255 chars (SQLAlchemy `DataError` / psycopg `StringDataRightTruncation`, unhandled; verified for `name`, and no row is written), or DB unreachable ([KI-003](14_KNOWN_ISSUES.md#ki-003)) |

Note: any `IntegrityError` is reported as a duplicate name. Today the only constraint that can raise one is the unique name, so this is accurate for now.

### `GET /api/v1/sources/`: `IMPLEMENTED · UNCOMMITTED`
Returns all rows, unpaginated: `200` → `[DataSourceResponse, ...]` (verified). Returns `500` if the DB is unreachable (verified).

---

## 3. Planned endpoints (`PROPOSED`, not implemented)

These are suggestions to support [F-006/F-007](09_FEATURES.md). Paths and shapes are not decided.

| Method | Path | Purpose |
|---|---|---|
| POST | `/api/v1/ingestion/runs` | Trigger an ingestion for a source/dataflow; returns run id |
| GET | `/api/v1/ingestion/runs/{id}` | Run status and record count |
| GET | `/api/v1/indicators` | List indicators (filter by source) |
| GET | `/api/v1/indicators/{id}/observations` | Time series with `start_period`, `end_period`, `geography` filters |
| POST | `/api/v1/briefs` | Generate a brief ([07](07_AI_RAG.md)) |

Proposed cross-cutting changes: a consistent error envelope, 503 for DB unavailability, input length constraints mirroring column sizes, pagination on list endpoints, and auth on write endpoints.
