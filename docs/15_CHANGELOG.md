# 15 — Changelog

Related: [08 Roadmap](08_ROADMAP.md) · [14 Known issues](14_KNOWN_ISSUES.md)

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/). There are **no git tags**. The version numbers shown are the `version=` string in `FastAPI(...)` in `backend/app/main.py`. That string changed from `0.1.0` to `0.2.0` in `56a9dde`.

## [Unreleased]: working tree on `feature/abs-api-integration` (staged, not committed, as of 2026-12-15)

### Added
- `get_db` session dependency (`backend/app/db/database.py`).
- `GET /api/v1/database/health` DB connectivity check (`backend/app/api/database.py`).
- Data-source registry: `POST` and `GET /api/v1/sources/` (`backend/app/api/data_sources.py`) with Pydantic schemas `DataSourceCreate` and `DataSourceResponse` (`backend/app/schemas/data_source.py`).
- SDMX-JSON → flat records transformer (`backend/app/services/abs_transformer.py`) and its unit test.
- `scripts/inspect_abs_response.py`, which prints the structure of a live ABS response.
- `pytest.ini` (`pythonpath = .`, `testpaths = tests`).
- `backend/__init__.py`.
- Documentation system: `docs/00`–`15`, `docs/adr/`, and root `AGENTS.md`. `docs/decisions.md` migrated to ADR-0001…0003.
- Documentation review (2026-12-15, second pass): two-axis status convention (implementation vs. repository); `02` supported vs. observed versions and runtime roles; `03` data paths, layer responsibilities, failure boundaries and data lifecycle; `01` repository facts separated from owner goals; `AGENTS.md` git-safety, API-contract, data-provenance and scope rules; proposed ADR-0007 (observation identity). KI-006 and KI-016 strengthened with live-verified evidence.
- ADR review (2026-12-15): ADR-0003 implementation check, owner text separated from added context; ADR-0004 separates unique constraints, (unimplemented) upserts and (unevaluated) pgvector; ADR-0005 technical review and multi-provider assumptions; ADR-0006 states `create_all` is not a migration system and details the proposed Alembic sequence; ADR-0007 (still Proposed) adds a design-by-concern section and three owner questions.
- Documentation audit (2026-12-15): corrected verification claims, untracked `frontend/` status, diagram syntax and roadmap alignment; added missing limitations to KI-009 and KI-012.

### Changed
- `backend/app/main.py` registers the database and data-sources routers.
- `backend/app/models/__init__.py`: leading blank line removed (no functional change).

### Known issues introduced
- KI-002, KI-003, KI-005, KI-006, KI-014, KI-015 ([14_KNOWN_ISSUES](14_KNOWN_ISSUES.md)).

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
