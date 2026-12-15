# 15 — Changelog

Related: [08 Roadmap](08_ROADMAP.md) · [14 Known issues](14_KNOWN_ISSUES.md)

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/). There are **no git tags**. The version numbers shown are the `version=` string in `FastAPI(...)` in `backend/app/main.py`. That string changed from `0.1.0` to `0.2.0` in `56a9dde`.

## [Unreleased]: `feature/abs-api-integration`, committed locally and not pushed (as of 2026-12-15)

### docs: refresh documentation to the committed state
- Status labels, KI-001/005/006/018, testing strategy (SQLite limitations) and changelog updated to the committed state. `docs/decisions.md` references corrected. ADR-0007 remains **Proposed**.

### `b811a7a`: chore: use a placeholder password in .env.example
- `.env.example` uses an unmistakable placeholder password.

### `c43d026`: fix: harden ABS SDMX-JSON transformer
- Validates series-key structure; keeps all series dimensions in `dimensions`; `None` instead of `KeyError` for absent `MEASURE`/`REGION`/`FREQ`; resolves dataset-, series- and observation-level attributes (`status` from `OBS_STATUS`, plus `unit_measure`, `unit_mult`, `obs_comment`, `attributes`). `series_key` semantics and null-value retention unchanged. No schema change.
- Real ABS SDMX-JSON fixtures (`tests/fixtures/abs/`: RES_DWELL ×2, CPI, BOP, JV) and fixture-based transformer tests, including error paths.

### `423c25b`: test: add data sources API and database health tests
- Tests for `POST`/`GET /api/v1/sources/`, `GET /api/v1/database/health` and `get_db` session closing, on an isolated in-memory SQLite database per test.
- `tests/conftest.py`: test-only `DATABASE_URL`, so the suite needs neither `.env` nor PostgreSQL (mitigates KI-001 for tests only).

### `0298797`: docs: add project documentation, ADRs and agent guidance
- Documentation system: `docs/00`–`15`, `docs/adr/` (ADR-0001…0007; ADR-0007 **Proposed**), and root `AGENTS.md`. `docs/decisions.md` migrated to ADR-0001…0003 and removed (in history at `01440a3`).
- Includes the documentation audit and review passes of 2026-12-15: two-axis status convention; supported vs. observed versions; data paths, failure boundaries and data lifecycle; git-safety, API-contract, data-provenance and scope rules for agents; ADR review (provenance labelling, ADR-0005 technical review, ADR-0006 Alembic sequence, ADR-0007 design by concern).

### `df201b0`: feat: add ABS SDMX-JSON transformer
- SDMX-JSON → flat records transformer (`backend/app/services/abs_transformer.py`) and its unit test.
- `scripts/inspect_abs_response.py`, which prints the structure of a live ABS response.

### `67bd680`: feat: add data sources API and database health check
- `get_db` session dependency (`backend/app/db/database.py`).
- `GET /api/v1/database/health` DB connectivity check (`backend/app/api/database.py`).
- Data-source registry: `POST` and `GET /api/v1/sources/` (`backend/app/api/data_sources.py`) with Pydantic schemas `DataSourceCreate` and `DataSourceResponse` (`backend/app/schemas/data_source.py`).
- `pytest.ini` (`pythonpath = .`, `testpaths = tests`); `backend/__init__.py`.
- `backend/app/main.py` registers the database and data-sources routers; `backend/app/models/__init__.py`: leading blank line removed (no functional change).
- Known issues introduced: KI-002, KI-003, KI-005, KI-006, KI-014, KI-015 ([14_KNOWN_ISSUES](14_KNOWN_ISSUES.md)).

## [0.2.0]: `feature/abs-api-integration` (pushed, not merged to `main`)

### `01440a3`: feat: add PostgreSQL database and data models (2026-12-13)
- SQLAlchemy engine, session factory and `Base` (`backend/app/db/database.py`). `DATABASE_URL` added to `.env.example`.
- Models: `DataSource`, `Indicator`, `Observation`, `IngestionRun` ([04_DATABASE](04_DATABASE.md)).
- `scripts/create_tables.py` and `scripts/check_database.py`.
- `sqlalchemy` and `psycopg[binary]` added to `requirements.txt`.
- `docs/decisions.md` with DEC-001…003.

### `56a9dde`: feat: integrate ABS data API (2026-12-13)
- `fetch_abs_data` with `ABSAPIError`/`ABSAPITimeoutError` (`backend/app/services/abs_client.py`).
- `GET /api/v1/abs/data/{dataflow}/{data_key}` (`backend/app/api/abs.py`).
- Unit tests for the client (`tests/unit/test_abs_client.py`).
- API version bumped to `0.2.0`.

## [0.1.0]: `main`

### `736a093`: feat: add initial FastAPI backend (2026-12-13)
- FastAPI app with `GET /` and `GET /health`. `requirements.txt` (fastapi, uvicorn, httpx, python-dotenv, pydantic, pytest). Health test.

### `8c5df5a`: chore: initialise project structure (2026-12-13)
- Package skeleton, `.gitignore`, empty `README.md` and `.env.example`.

### `c3c0ed4`: Initial commit (2026-12-13)
- MIT `LICENSE`.
