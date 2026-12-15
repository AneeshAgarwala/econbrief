# 11 — Testing Strategy

Related: [09 Features](09_FEATURES.md) · [10 Coding standards](10_CODING_STANDARDS.md) · [12 Setup](12_SETUP.md) · [14 Known issues](14_KNOWN_ISSUES.md)

> Status tags are defined in [00_OVERVIEW](00_OVERVIEW.md#status-legend).

## 1. Current setup
- **Framework:** pytest (9.2.0 observed).
- **Config:** `pytest.ini` (`UNCOMMITTED`): `pythonpath = .`, `testpaths = tests`.
- **Run:** from the repo root with the venv active: `python -m pytest` (or `pytest`).
- **Layout:** `tests/unit/` only. There are no integration, end-to-end or contract tests.

## 2. Last verified run

Run on **2026-12-13**, Windows, Python 3.14.10, against the working tree:

```
collected 5 items
tests/unit/test_abs_client.py::test_fetch_abs_data_success        PASSED
tests/unit/test_abs_client.py::test_fetch_abs_data_server_error   PASSED
tests/unit/test_abs_client.py::test_fetch_abs_data_timeout        PASSED
tests/unit/test_abs_transformer.py::test_transform_abs_response   PASSED
tests/unit/test_health.py::test_health_check                      PASSED
5 passed, 1 warning
```

- **Warning:** `StarletteDeprecationWarning: Using httpx with starlette.testclient is deprecated; install httpx2 instead` ([KI-013](14_KNOWN_ISSUES.md#ki-013)).
- **Environment dependency (verified):** with `DATABASE_URL` empty, collection fails: `ERROR tests/unit/test_health.py - RuntimeError: DATABASE_URL is not configured.` The suite only passes because a local `.env` exists ([KI-001](14_KNOWN_ISSUES.md#ki-001)). No test connects to the database. The URL just has to be set.

Re-run on **2026-12-15** during the documentation audit, with the same result (`5 passed, 1 warning`).

This section records a run. Re-run before claiming results, and update the date if you change it.

## 3. What is covered

| Test file | Unit under test | Technique | Covers |
|---|---|---|---|
| `test_abs_client.py` | `fetch_abs_data` | `monkeypatch` replaces `httpx.get` | success, HTTP 503 → `ABSAPIError`, timeout → `ABSAPITimeoutError` |
| `test_abs_transformer.py` | `transform_abs_response` | inline SDMX-JSON fixture | happy path: 2 series × 2 periods |
| `test_health.py` | `GET /health` | FastAPI `TestClient` | 200 + body |

## 4. Coverage gaps

No coverage tool is configured. These gaps come from reading the code:

| Area | Missing tests |
|---|---|
| ABS client | connection error (`RequestError`), invalid JSON, the params/headers sent |
| ABS route | 200/502/504/422 mapping at the HTTP level |
| Transformer | no datasets, wrong or multiple observation dimensions, out-of-range indexes, null values, invalid values, missing `MEASURE/REGION/FREQ` |
| Data-sources API | create 201, duplicate 409, invalid URL 422, list, oversize input |
| DB health | connected and unreachable |
| Models | DDL/constraint expectations (e.g. the unique observation key, nullability) |

## 5. Strategy going forward (`PROPOSED`)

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
5. **Decouple from `.env`.** Once [KI-001](14_KNOWN_ISSUES.md#ki-001) is fixed, `pytest` should pass on a clean checkout with no database configured.
6. **CI.** Run unit tests on every push, and integration tests with a Postgres service container ([13](13_DEPLOYMENT.md)).

## 6. Definition of done for a change (testing)
- New behaviour has unit tests, including at least one failure path.
- The full suite passes locally. Paste the actual summary line into the PR.
- Bugs fixed from [14_KNOWN_ISSUES](14_KNOWN_ISSUES.md) get a regression test.
