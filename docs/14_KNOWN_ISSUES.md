# 14 — Known Issues

Related: [08 Roadmap](08_ROADMAP.md) · [11 Testing](11_TESTING.md) · [15 Changelog](15_CHANGELOG.md)

This is the single register of bugs, limitations and technical debt. Other docs link here rather than repeating the details.

- **Severity:** **High** = incorrect behaviour or blocks planned work. **Medium** = degraded behaviour or a risk. **Low** = hygiene.
- **Evidence:** **Reproduced** = observed on 2026-12-13 by running code (KI-001, KI-003 and the test results were re-checked on 2026-12-15). **Code inspection** = found by reading the code; not exercised.
- When fixing an issue: add a regression test, move its row to *Resolved* with the commit hash, and add a line to [15_CHANGELOG](15_CHANGELOG.md).

## Summary

| ID | Title | Severity | Evidence | Status |
|---|---|---|---|---|
| KI-001 | App and tests fail to import without `DATABASE_URL` | High | Reproduced | Open (tests mitigated in `423c25b`) |
| KI-002 | DB failures surface as unhandled 500s | Medium | Reproduced | Open |
| KI-003 | Oversize input causes 500 instead of 422 | Medium | Reproduced | Open |
| KI-004 | `indicators.unit`/`frequency` are implicitly NOT NULL | Medium | Reproduced (DDL) | Open |
| KI-005 | Transformer can emit `value=None`; `observations.value` is NOT NULL | High | Reproduced | Open |
| KI-006 | Transformer is hard-wired to `MEASURE/REGION/FREQ`; series keys are positional (can overwrite the wrong series); mapping is lossy | High | Reproduced (incl. live ABS, 2026-12-15) | Open (defensive parts addressed in `c43d026`; identity awaits ADR-0007) |
| KI-007 | Ingestion not wired; `data_sources` registry unused by the client | High (for the roadmap) | Code inspection | Open |
| KI-008 | No migrations; `create_all` doesn't alter tables | Medium | Code inspection | Open |
| KI-009 | Schema lacks indicator uniqueness, lineage, timestamps and FK indexes | Medium | Reproduced (DDL) | Open |
| KI-010 | `scripts/check_database.py` checks nothing | Low | Code inspection | Open |
| KI-011 | Scripts fail when run by file path | Low | Reproduced | Open |
| KI-012 | Unpinned dependencies; Python version undeclared | Medium | Code inspection | Open |
| KI-013 | Starlette TestClient deprecation warning | Low | Reproduced | Open |
| KI-014 | `HttpUrl` normalisation alters stored `base_url` | Low | Reproduced | Open |
| KI-015 | `/api/v1/sources` without slash returns 307 | Low | Reproduced | Open |
| KI-016 | ABS proxy: no validation, retries, caching or upstream error detail; upstream 4xx reported as 502 | Medium | Code inspection | Open |
| KI-017 | `README.md` is empty | Low | Code inspection | Open |
| KI-018 | Feature-branch commits are not pushed; `main` is far behind | Medium | Reproduced (`git status`) | Open |
| KI-019 | No CI, lint, format or type-check tooling | Medium | Code inspection | Open |
| KI-020 | No authentication; write endpoint is public | Medium (High once deployed) | Code inspection | Open |

---

<a id="ki-001"></a>
### KI-001: App and tests fail to import without `DATABASE_URL`
- **Where:** `backend/app/db/database.py` raises `RuntimeError` at import if `DATABASE_URL` is unset. `main.py` imports the DB routers, so every import of the app fails.
- **Reproduced:** `DATABASE_URL= python -c "import backend.app.main"` → `RuntimeError: DATABASE_URL is not configured.` `DATABASE_URL= pytest` → collection error in `test_health.py`.
- **Impact:** the test suite depends on a local `.env`. CI on a clean checkout would fail. `/health` liveness depends on DB configuration.
- **Mitigation (tests only, `tests/conftest.py` in `423c25b`, 2026-12-15):** `tests/conftest.py` sets a test-only in-memory SQLite `DATABASE_URL` before the app is imported, so the suite no longer needs `.env` or PostgreSQL. Verified: the suite passes with a shell `DATABASE_URL` pointing at an unreachable server. The application itself still raises at import.
- **Suggested fix:** lazy engine creation, or a `pydantic-settings` object ([10 §3](10_CODING_STANDARDS.md#3-proposed-standards)).

<a id="ki-002"></a>
### KI-002: DB failures surface as unhandled 500s
- **Where:** `api/database.py`, `api/data_sources.py`.
- **Reproduced:** with an unreachable DB URL, both `GET /api/v1/database/health` and `GET /api/v1/sources/` return `500 Internal Server Error` (plain text).
- **Impact:** a health endpoint that cannot report "unhealthy" cleanly. Orchestrators cannot distinguish a crash from the DB being down.
- **Suggested fix:** catch `OperationalError` (or `SQLAlchemyError`) and return 503 with a JSON body.

<a id="ki-003"></a>
### KI-003: Oversize input causes 500 instead of 422
- **Where:** `schemas/data_source.py` has no length limits, while the columns are `VARCHAR(100)` and `VARCHAR(255)`.
- **Reproduced:** `POST /api/v1/sources/` with a 101-character name → 500 (`DataError` / `StringDataRightTruncation`). Row count is unchanged, so nothing is written.
- **Suggested fix:** `name: str = Field(min_length=1, max_length=100)`; constrain `base_url` length to ≤ 255.

<a id="ki-004"></a>
### KI-004: `indicators.unit` and `frequency` are implicitly NOT NULL
- **Where:** `models/indicator.py` declares `Mapped[str]` with `mapped_column(String(...))` and no `nullable=`. SQLAlchemy infers NOT NULL.
- **Reproduced:** compiled DDL shows `unit VARCHAR(50) NOT NULL, frequency VARCHAR(30) NOT NULL`.
- **Impact:** the model's look (no `nullable=False`, unlike the sibling columns) suggests these were meant to be optional. The intent is `UNKNOWN`. Inserting an indicator without a unit will fail.
- **Fix:** decide intent; use `Mapped[str | None]` if optional. Requires a migration if tables already exist (KI-008).

<a id="ki-005"></a>
### KI-005: Transformer can emit `value=None`; `observations.value` is NOT NULL
- **Where:** `services/abs_transformer.py` returns `value=None` for null observations. `models/observation.py` has `value ... nullable=False`.
- **Reproduced:** a series with observation `[None, 0]` → record `value` is `None`.
- **Impact:** the first real ingestion containing a missing value would raise `IntegrityError`.
- **Real example:** `ABS,BOP` returns null values with `OBS_STATUS = q` ("not available") (fixture `tests/fixtures/abs/bop_not_available.json`).
- **Transformer (hardening, `c43d026`):** null observations are deliberately **retained**, now with `status` set from `OBS_STATUS`. The conflict with the NOT NULL column is unchanged.
- **Fix options (owner decision):** skip null observations, **or** make `value` nullable and store `status` to explain why ([ADR-0007 §6.6](adr/0007-observation-identity-and-provenance.md#66-missing-value-semantics), Proposed).

<a id="ki-006"></a>
### KI-006: Transformer is hard-wired to `MEASURE/REGION/FREQ`; series keys are positional; mapping is lossy
- **Reproduced (as committed, `df201b0`):** a structure without `REGION` → `KeyError: 'REGION'`; a series key with fewer parts than dimensions → unchecked `IndexError`.
- **Details:**
  - `series_key` (e.g. `0:1:0`) is made of positional indexes into *that response's* value lists. **Verified against the live ABS API (2026-12-15):** Rest of NSW is `0:1:0` when requested with Greater Sydney, but `0:0:0` when requested alone, and `0:0:0` was Greater Sydney's key in the first request. Under the `(indicator_id, series_key, period)` unique key, an upsert would therefore **overwrite Greater Sydney's value with Rest of NSW's**. This is silent corruption, not just duplication. Now pinned by `test_series_key_semantics_are_unchanged_and_positional`. Options are in [ADR-0007](adr/0007-observation-identity-and-provenance.md) (Proposed).
  - Only `dataSets[0]` is read.
  - `geography_code`, `measure_*`, `frequency_code`, `dimensions`, `unit_mult` and other attributes have no destination column (see [04 §5](04_DATABASE.md#5-design-gaps)).
- **Addressed by the 2026-12-15 hardening (`c43d026`; tested on five real ABS responses):**
  - All series dimensions are kept generically (`dimensions`: code + name); absent `MEASURE`/`REGION`/`FREQ` give `None` instead of `KeyError`.
  - Attributes are resolved at their declared level (dataset, series, observation): `status` carries `OBS_STATUS`; `unit_measure`, `unit_mult`, `obs_comment` and an `attributes` dict are reported. `UNIT_MULT` is not applied to the value.
  - Malformed series keys and out-of-range dimension, time or attribute indexes raise `ValueError`.
- **Still open:** stable series identity. `series_key` semantics are deliberately unchanged; replacing it is part of [ADR-0007](adr/0007-observation-identity-and-provenance.md), which is **Proposed** and awaits the owner. Compatibility with other dataflows or providers is not established beyond the tested ones.

<a id="ki-007"></a>
### KI-007: Ingestion not wired; `data_sources` registry unused by the client
- Nothing writes to `indicators`, `observations` or `ingestion_runs`. The transformer is not called anywhere.
- `abs_client.BASE_URL` is a hard-coded constant, so the `data_sources.base_url` row has no effect.
- **Plan:** [06 §5](06_DATA_PIPELINE.md#5-planned-ingestion-pipeline), [F-006](09_FEATURES.md#f-006-ingestion-pipeline-planned).

<a id="ki-008"></a>
### KI-008: No migrations
- `scripts/create_tables.py` uses `create_all`, which skips existing tables. Model changes (e.g. fixing KI-004 or KI-005) will not reach an existing database.
- **Fix:** Alembic with a baseline revision ([ADR-0006](adr/0006-schema-management-create-all.md)).

<a id="ki-009"></a>
### KI-009: Schema lacks indicator uniqueness, lineage, timestamps and FK indexes
- `indicators` has no uniqueness at all, so duplicate indicators are possible. `(source_id, code)` alone would also be insufficient: measure codes are only unique within a dataflow, and there is no dataflow column ([ADR-0007](adr/0007-observation-identity-and-provenance.md)).
- There is no `ingestion_run_id` on `observations`, so a value cannot be traced to the run that wrote it.
- There are no `created_at`/`updated_at` columns on any table.
- `indicators.source_id` and `ingestion_runs.source_id` have no index.
- `ingestion_runs.records_processed` has a Python-side default only (no `server_default`). `started_at` has no default at all. `status` columns are unconstrained free text.
- Foreign keys have no `ON DELETE` behaviour and the ORM relationships have no cascade, so deleting a source that has indicators or runs would fail. No delete endpoint exists yet.
- See the proposed revision in [04 §6](04_DATABASE.md#6-proposed-next-revision-proposed-not-accepted).

<a id="ki-010"></a>
### KI-010: `scripts/check_database.py` checks nothing
- It is a copy of the engine, session and `Base` definitions from `db/database.py` and runs no query. Its name is misleading, and the copy will drift from the real module.
- **Fix:** delete it, or make it import `engine` and run `SELECT 1`.

<a id="ki-011"></a>
### KI-011: Scripts fail when run by file path
- **Reproduced:** `python scripts/inspect_abs_response.py` → `ModuleNotFoundError: No module named 'backend'`. Use `python -m scripts.<name>` from the repo root ([12 §5](12_SETUP.md#5-utility-scripts)).

<a id="ki-012"></a>
### KI-012: Unpinned dependencies; Python version undeclared
- `requirements.txt` has no versions and there is no lock file or `pyproject.toml`. Fresh installs may pull breaking releases. Test-only dependencies (`pytest`) are mixed with runtime dependencies. Observed versions are in [02 §1](02_TECH_STACK.md#1-versions).

<a id="ki-013"></a>
### KI-013: Starlette TestClient deprecation warning
- **Reproduced:** `StarletteDeprecationWarning: Using httpx with starlette.testclient is deprecated; install httpx2 instead.` This is harmless today, but it may break on a future Starlette upgrade. Related to KI-012.

<a id="ki-014"></a>
### KI-014: `HttpUrl` normalisation alters stored `base_url`
- **Reproduced:** `https://data.api.abs.gov.au` is stored as `https://data.api.abs.gov.au/`. URLs with a path (e.g. `/rest`) are unchanged. This matters if `base_url` is later concatenated with paths (risk of `//`).

<a id="ki-015"></a>
### KI-015: `/api/v1/sources` without trailing slash returns 307
- **Reproduced.** Routes are declared as `"/"` under the prefix. Some clients do not follow redirects for POST. Use the trailing slash, or declare routes as `""`.

<a id="ki-016"></a>
### KI-016: ABS proxy limitations
- `start_period`/`end_period` are not validated.
- There are no retries or backoff for transient 5xx or timeouts, and no caching.
- Upstream error bodies are discarded (only the status code is reported).
- Every upstream non-2xx, including 4xx caused by the caller's own dataflow, key or period, is reported as **502 Bad Gateway**. A client mistake looks like an upstream failure (code inspection; only a 503 is tested).
- The raw SDMX-JSON is returned untransformed.
- There is no rate limiting toward the ABS API.

<a id="ki-017"></a>
### KI-017: `README.md` is empty
- The project has no entry point for new readers. Suggested content: a summary, a quick start linking [12_SETUP](12_SETUP.md), and a link to [docs/00_OVERVIEW](00_OVERVIEW.md).

<a id="ki-018"></a>
### KI-018: Feature-branch commits are not pushed; `main` is far behind
- As of 2026-12-15, `feature/abs-api-integration` has local commits after `01440a3` that are **not pushed**: `67bd680` (data-sources API, DB health, `get_db`, `pytest.ini`), `df201b0` (transformer, its test, inspection script), `0298797` (documentation), `423c25b` (endpoint tests, `tests/conftest.py`), `c43d026` (transformer hardening, ABS fixtures), `b811a7a` (`.env.example` placeholder) and the documentation refresh. Unpushed commits exist on one machine only.
- `main` contains only `736a093` (initial FastAPI). Nothing from the feature branch has been merged or reviewed.

<a id="ki-019"></a>
### KI-019: No CI, lint, format or type-check tooling
- Inconsistent formatting is visible (leading blank lines, missing final newlines). See the proposals in [10 §3](10_CODING_STANDARDS.md#3-proposed-standards) and [13 §2](13_DEPLOYMENT.md#2-proposed-path-to-production-proposed).

<a id="ki-020"></a>
### KI-020: No authentication
- `POST /api/v1/sources/` lets anyone with network access create rows. This is acceptable for local development but must be fixed before any deployment. The auth model is `UNKNOWN` (Q7).

---

## Resolved

_None yet._
