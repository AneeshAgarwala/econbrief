# 10 — Coding Standards

Related: [03 Architecture](03_ARCHITECTURE.md#3-layering-rules) · [11 Testing](11_TESTING.md) · [AGENTS.md](../AGENTS.md)

> Section 2 records conventions **observed in the code**; follow them. Section 3 lists `PROPOSED` standards that are not yet adopted or enforced by tooling. There is no linter, formatter, type checker or pre-commit configuration in the repository.

## 1. Language and runtime
- Python. The local venv is 3.14.10; the code needs ≥ 3.10. The declared minimum is `UNKNOWN` (Q8).
- Dependencies go in `requirements.txt` (currently unpinned, [KI-012](14_KNOWN_ISSUES.md#ki-012)).

## 2. Observed conventions (follow these)

### Project structure and imports
- Use **absolute imports rooted at `backend`**: `from backend.app.services.abs_client import fetch_abs_data`. Commands therefore run from the repo root (`pytest.ini` sets `pythonpath = .`).
- Layers: `api/` (routers), `services/` (integration and domain logic, no FastAPI imports), `schemas/` (Pydantic), `models/` (ORM, **one model per file**), `db/` (engine and session). See [03 §3](03_ARCHITECTURE.md#3-layering-rules).
- Each router module exposes `router = APIRouter()`. The prefix and tags are set in `main.py` via `include_router`, not in the router itself.
- Re-export new models from `backend/app/models/__init__.py` so that `create_all` sees them (`scripts/create_tables.py` imports them from there).

### FastAPI
- Endpoints are currently sync `def`. Stay consistent unless you switch a whole path to async (e.g. `httpx.AsyncClient` + async DB).
- Use the `get_db` dependency for sessions: `db: Session = Depends(get_db)`.
- Use `response_model=` and explicit `status_code=` for create endpoints (`201`).
- Required query parameters are declared with `Query(...)`.

### Errors
- Services raise **domain exceptions** (e.g. `ABSAPIError`, with `ABSAPITimeoutError` as a subclass). Chain them with `raise ... from exc`.
- Routers translate domain exceptions to `HTTPException`: timeout → 504, upstream failure → 502, uniqueness conflict → 409.
- Roll back the session on DB errors before raising (`db.rollback()`).

### ORM
- SQLAlchemy 2.0 typed style: `Mapped[T]` + `mapped_column(...)`.
- **Nullability rule:** with `Mapped[T]`, SQLAlchemy creates a NOT NULL column unless you write `Mapped[T | None]` or pass `nullable=True` explicitly. State it explicitly every time ([KI-004](14_KNOWN_ISSUES.md#ki-004)).
- Monetary or statistical values use `Numeric` + `Decimal`, never `Float`.
- Name constraints explicitly (e.g. `uq_observation_series_period`).

### Schemas
- Pydantic v2: `model_config = {"from_attributes": True}` on response models built from ORM objects.
- Use Pydantic types for validation (`HttpUrl`). Mirror DB column limits with `Field(max_length=...)`; this is currently missing ([KI-003](14_KNOWN_ISSUES.md#ki-003)).

### Style
- Docstrings on public service functions (present in `abs_client`, `abs_transformer`).
- Comments explain *why* or non-obvious structure (see the transformer).
- Constants in UPPER_CASE at module level (`BASE_URL`).

### Configuration and secrets
- Read configuration from environment variables. `.env` is loaded by python-dotenv.
- **Never commit `.env`.** Only `.env.example` is tracked (`.gitignore` enforces this). Add every new variable to `.env.example` with a placeholder value.

### Git workflow
- Branch per feature off `main`: `feature/<topic>`.
- Conventional-commit subjects: `feat: ...`, `chore: ...` (observed). Use `fix:`, `docs:`, `test:`, `refactor:` as appropriate.
- Keep commits coherent: one feature or concern per commit.

## 3. Proposed standards

Status: `PROPOSED`, not yet adopted.

| Proposal | Why |
|---|---|
| **Ruff** for lint and format (or Black + isort) | Remove the inconsistent leading blank lines and missing final newlines seen across files |
| **mypy** or **pyright** in CI | The code already uses type hints; enforce them |
| **pydantic-settings** `Settings` object instead of an import-time `os.getenv` | Fixes [KI-001](14_KNOWN_ISSUES.md#ki-001); typed config; easy test overrides |
| Pin dependencies (`pip-tools` / `uv lock`) and declare the Python version (`pyproject.toml`) | Reproducible builds ([KI-012](14_KNOWN_ISSUES.md#ki-012)) |
| Persistence in services, not routers, once ingestion lands | Keeps routers thin and ingestion reusable from CLI and API |
| Structured logging (`logging` with JSON in prod) | There is currently no logging at all |
| A single error-envelope schema | Consistent client handling ([05 §3](05_API.md#3-planned-endpoints-proposed-not-implemented)) |
| Pre-commit hooks | Run ruff, mypy and fast tests locally |

Record adoption of any of these in an ADR and update this section.
