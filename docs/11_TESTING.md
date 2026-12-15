# 11 — Testing Strategy

Related: [09 Features](09_FEATURES.md) · [10 Coding standards](10_CODING_STANDARDS.md) · [12 Setup](12_SETUP.md) · [14 Known issues](14_KNOWN_ISSUES.md)

> Status tags are defined in [00_OVERVIEW](00_OVERVIEW.md#status-legend).

## 1. Current setup
- **Framework:** pytest (9.2.0 observed).
- **Config:** `pytest.ini` (`COMMITTED`, `67bd680`): `pythonpath = .`, `testpaths = tests`.
- **Run:** from the repo root with the venv active: `python -m pytest` (or `pytest`).
- **Layout:** `tests/unit/`, shared fixtures in `tests/conftest.py`, real ABS responses in [`tests/fixtures/abs/`](../tests/fixtures/abs/README.md). There are no integration (real PostgreSQL), end-to-end or live contract tests.
- **Isolation:** `tests/conftest.py` (`423c25b`) sets a test-only `DATABASE_URL` (in-memory SQLite) before the app is imported. The suite therefore reads no value from `.env`, needs no running PostgreSQL, and makes no network calls ([KI-001](14_KNOWN_ISSUES.md#ki-001) remains open for the app itself).

## 2. Last verified run

Run on **2026-12-15**, Windows, Python 3.14.10, against the branch after `b811a7a` (the documentation refresh changes no code):

```
collected 32 items
tests/unit/test_abs_client.py ...                       3 passed
tests/unit/test_abs_transformer.py .                    1 passed
tests/unit/test_abs_transformer_fixtures.py .............. 14 passed
tests/unit/test_data_sources_api.py ........            8 passed
tests/unit/test_database_health.py .....                5 passed
tests/unit/test_health.py .                             1 passed
32 passed, 1 warning
```

- **Warning:** `StarletteDeprecationWarning: Using httpx with starlette.testclient is deprecated; install httpx2 instead` ([KI-013](14_KNOWN_ISSUES.md#ki-013)).
- **Isolation check (verified):** the same 32 tests pass with a shell `DATABASE_URL` pointing at an unreachable PostgreSQL server, confirming the suite neither uses that value nor connects to PostgreSQL.
- Before this change, the suite (5 tests) needed a local `.env`: with `DATABASE_URL` empty, collection failed with `RuntimeError: DATABASE_URL is not configured.`

This section records a run. Re-run before claiming results, and update the date if you change it.

## 3. What is covered

| Test file | Unit under test | Technique | Covers |
|---|---|---|---|
| `test_abs_client.py` | `fetch_abs_data` | `monkeypatch` replaces `httpx.get` | success, HTTP 503 → `ABSAPIError`, timeout → `ABSAPITimeoutError` |
| `test_abs_transformer.py` | `transform_abs_response` | inline SDMX-JSON fixture | happy path: 2 series × 2 periods |
| `test_abs_transformer_fixtures.py` (`c43d026`) | `transform_abs_response` | five real ABS responses; malformed copies of them | all dimensions kept; attributes at dataset/series/observation level; null values retained with `OBS_STATUS`; `UNIT_MULT` reported, not applied; positional `series_key` unchanged; malformed key, out-of-range dimension/time/attribute index → `ValueError`; missing attribute section tolerated |
| `test_data_sources_api.py` (`423c25b`) | `POST`/`GET /api/v1/sources/` | `TestClient`, `get_db` overridden with in-memory SQLite | 201 + body (incl. `HttpUrl` trailing slash, KI-014); list; duplicate → 409 with original kept; session usable after 409; invalid URL / missing field → 422; no slash → 307 (KI-015) |
| `test_database_health.py` (`423c25b`) | `GET /api/v1/database/health`, `get_db` | `TestClient`; fake sessions | connected → 200 + body; DB unavailable → 500 (records current behaviour, KI-002); `get_db` closes the session on success and on failure; suite uses SQLite, not the local DB |
| `test_health.py` | `GET /health` | FastAPI `TestClient` | 200 + body |

## 4. SQLite test database limitations

The endpoint tests run against SQLite, not PostgreSQL. They prove the routers, schemas, session handling and error mapping, **not** PostgreSQL behaviour. Specifically, they cannot detect:

| PostgreSQL behaviour | Why SQLite misses it |
|---|---|
| `VARCHAR(n)` length limits (oversize name → `DataError` → 500, [KI-003](14_KNOWN_ISSUES.md#ki-003)) | SQLite does not enforce declared string lengths |
| `NUMERIC(20,6)` rounding and overflow | SQLite has no fixed-precision decimal storage |
| `TIMESTAMP WITH TIME ZONE` semantics | SQLite stores datetimes as text |
| psycopg driver errors, connection-pool and `pool_pre_ping` behaviour | Different driver; one shared in-memory connection |
| `INSERT … ON CONFLICT` (future upserts) and PostgreSQL-specific SQL | Dialect differences |
| Constraint error details | SQLite reports `IntegrityError` too, but with different messages |

These need integration tests against a disposable PostgreSQL database (§6, `PROPOSED`).

## 5. Coverage gaps

No coverage tool is configured. These gaps come from reading the code:

| Area | Missing tests |
|---|---|
| ABS client | connection error (`RequestError`), invalid JSON, the params/headers sent |
| ABS route | 200/502/504/422 mapping at the HTTP level |
| Transformer | multiple datasets; attribute values without an `id`; any non-ABS provider |
| Data-sources API | oversize input (needs PostgreSQL, §4) |
| Models | DDL/constraint expectations on PostgreSQL (e.g. the unique observation key, nullability) |

## 6. Strategy going forward (`PROPOSED`)

```mermaid
flowchart BT
    U["Unit tests<br/>services, transformer, schemas<br/>no network, no DB"] --> I["Integration tests<br/>routers + real Postgres (test DB)<br/>ingestion upserts"]
    I --> C["Contract / smoke tests<br/>live ABS API, opt-in marker"]
    C --> E["Eval tests (AI, later)<br/>numeric faithfulness, golden briefs"]
```

1. **Unit (fast, default).** No network, no DB. Mock HTTP by monkeypatching or with `respx`. Keep SDMX fixtures in `tests/fixtures/`, ideally captured from real responses via `scripts/inspect_abs_response.py`.
2. **Integration.** A dedicated test database (e.g. `econbrief_test`, or a disposable Postgres container). Override `get_db` with `app.dependency_overrides`. Wrap each test in a transaction that is rolled back.
3. **Live contract.** Mark tests that hit the real ABS API (e.g. `@pytest.mark.live`) and exclude them by default.
4. **AI evals.** See [07 §6](07_AI_RAG.md#6-evaluation-and-safety-proposed).
5. **Decouple from `.env`.** Done for the test suite (`tests/conftest.py`, `423c25b`); the application still needs [KI-001](14_KNOWN_ISSUES.md#ki-001) fixed.
6. **CI.** Run unit tests on every push, and integration tests with a Postgres service container ([13](13_DEPLOYMENT.md)).

## 7. Definition of done for a change (testing)
- New behaviour has unit tests, including at least one failure path.
- The full suite passes locally. Paste the actual summary line into the PR.
- Bugs fixed from [14_KNOWN_ISSUES](14_KNOWN_ISSUES.md) get a regression test.
