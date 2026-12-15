# AGENTS.md: Coding-Agent Harness for EconBrief

These instructions are for AI coding agents and human contributors working in this repository. Read this file fully before changing anything. Full documentation: [`docs/00_OVERVIEW.md`](docs/00_OVERVIEW.md).

## 1. Project in one paragraph

EconBrief is a Python **FastAPI** backend ("Economic Research Intelligence Platform"). Today it proxies data from the **Australian Bureau of Statistics (ABS)** SDMX API, flattens SDMX-JSON into records (transformer, not yet wired in), and defines a **PostgreSQL** schema (SQLAlchemy 2.x) for data sources, indicators, observations and ingestion runs. **Not built yet:** the ingestion pipeline that writes observations (the ABS proxy stores nothing), query APIs, the frontend (`frontend/` is an empty, untracked local folder), AI/RAG briefs, CI and deployment. Never describe planned features as implemented.

Status uses two independent axes ([legend](docs/00_OVERVIEW.md#status-legend)):
- **Implementation:** `IMPLEMENTED` / `PLANNED` / `PROPOSED` / `UNKNOWN`.
- **Repository:** `COMMITTED` / `UNCOMMITTED` / `UNTRACKED`.

Write them together, e.g. `IMPLEMENTED · UNCOMMITTED`. Code can be implemented locally and still uncommitted; these states don't contradict each other.

## 0. Before you edit anything

1. **Inspect git state first:** `git status`, `git diff` and `git diff --cached`. Note which changes already exist, staged or not, and who made them. **Do not assume a file you can see locally is committed.**
2. **Never overwrite or discard user changes.** No `git checkout -- <file>`, `git restore`, `git reset --hard`, `git clean`, `git stash drop`, and no rewriting a file wholesale when it has changes you didn't make. Edit around existing changes. If your task conflicts with them, stop and ask.
3. Read this file and the owning doc for the area you are changing (§5).

## 2. Commands (run from the repo root)

| Task | Command |
|---|---|
| Activate venv | PowerShell `.\.venv\Scripts\Activate.ps1` · Git Bash `source .venv/Scripts/activate` |
| Install deps | `pip install -r requirements.txt` |
| Run tests | `python -m pytest` (last verified result: [docs/11_TESTING.md §2](docs/11_TESTING.md#2-last-verified-run)) |
| Run API | `python -m uvicorn backend.app.main:app --reload` → <http://127.0.0.1:8000/docs> |
| Create tables | `python -m scripts.create_tables` |
| Inspect a live ABS payload | `python -m scripts.inspect_abs_response` (network) |

Gotchas (verified unless noted):
- **`DATABASE_URL` must be set** (in `.env`) to import or run the app. Without it, `RuntimeError` at import ([KI-001](docs/14_KNOWN_ISSUES.md#ki-001)). The test suite does not need it: `tests/conftest.py` sets a test-only in-memory SQLite URL, so tests never read `.env` or touch PostgreSQL.
- Scripts must run as **modules** (`python -m scripts.x`). Running them by file path fails ([KI-011](docs/14_KNOWN_ISSUES.md#ki-011)).
- `create_all` does **not** migrate existing tables (documented SQLAlchemy behaviour; not exercised here) ([KI-008](docs/14_KNOWN_ISSUES.md#ki-008)).
- The canonical sources path is `/api/v1/sources/` (with slash); without it you get a 307.

## 3. Code map

```
backend/app/main.py          app + router registration (prefixes/tags set here)
backend/app/api/             routers: HTTP ↔ domain, exception → HTTP status mapping
backend/app/services/        external integrations + transforms (NO FastAPI imports)
backend/app/schemas/         Pydantic v2 request/response models
backend/app/models/          SQLAlchemy models, one per file, re-exported in __init__.py
backend/app/db/database.py   engine, SessionLocal, Base, get_db
scripts/                     dev utilities (run with python -m)
tests/conftest.py            test-only DATABASE_URL + in-memory SQLite fixtures (client, db_engine)
tests/unit/                  pytest unit tests
tests/fixtures/abs/          real ABS SDMX-JSON responses (see its README)
docs/                        documentation (see docs/00_OVERVIEW.md)
```

## 4. Rules

### Must
1. **Inspect before asserting.** Derive behaviour from the code. Do not invent endpoints, test results or decisions. If you didn't run it, say so.
2. **Follow existing conventions** ([docs/10_CODING_STANDARDS.md](docs/10_CODING_STANDARDS.md)): absolute `backend.app...` imports; services raise domain exceptions (`raise ... from exc`); routers map them (timeout → 504, upstream → 502, conflict → 409); `Depends(get_db)` for sessions; SQLAlchemy `Mapped[...]` with **explicit nullability**; `Numeric`/`Decimal` for values, never `Float`.
3. **Keep layering** ([ADR-0003](docs/adr/0003-separate-service-and-api-layers.md)): no HTTP calls in routers; no FastAPI imports in services.
4. **Test every change.** Add unit tests (including a failure path). Mock HTTP; don't hit the live ABS API in default tests. Run `python -m pytest` and report the actual summary line.
5. **New env vars** go into `.env.example` with a placeholder and into [docs/12_SETUP.md §6](docs/12_SETUP.md#6-environment-variables).
6. **New models** are re-exported from `backend/app/models/__init__.py`.
7. **Keep public API contracts stable.** Do not silently change a path, parameter, request or response shape, status code or error meaning of an existing endpoint. If a task requires a contract change, say so explicitly, get approval, and record it in [05_API](docs/05_API.md) and [15_CHANGELOG](docs/15_CHANGELOG.md).

### Data and ingestion rules
These apply to any code that fetches, transforms or stores provider data. They protect the traceability the product depends on.
1. **Preserve provenance.** Retain the raw source payload, or at minimum enough source metadata to reproduce the request: provider, dataflow, data key, period range, retrieval time, and the ingestion run. Never discard SDMX attributes such as `UNIT_MEASURE`, `UNIT_MULT` or `OBS_STATUS` without a recorded decision.
2. **Idempotent:** re-running the same ingestion must not create duplicates or change unrelated rows.
3. **Transactional:** a run's observations are committed all-or-nothing. The run's own status row must survive a rollback, so failures stay recorded.
4. **Never identify a series by the positional SDMX key** (e.g. `0:1:0`). It changes between requests ([KI-006](docs/14_KNOWN_ISSUES.md#ki-006)). The replacement design is [ADR-0007](docs/adr/0007-observation-identity-and-provenance.md), which is **Proposed**: do not implement it until the owner accepts it.
5. **Do not change models or the schema** without explicit approval ([Ask the user first](#ask-the-user-first)).

### Scope
- **Do not implement `PLANNED` or `PROPOSED` roadmap items without explicit user approval.** That includes items in [08_ROADMAP](docs/08_ROADMAP.md) and Proposed ADRs.
- You may **recommend** the next logical task and explain its dependencies (e.g. "ingestion depends on KI-006 and ADR-0007"). Do not start it, and do not widen the task you were given.
- **Report issues you discover**, with file and line and how you found them, in your final message. Add them to [14_KNOWN_ISSUES](docs/14_KNOWN_ISSUES.md) only if your task includes documentation. Do not fix unrelated issues opportunistically.

### Must not
- Read, print, commit or paste the contents of `.env`, or any credential.
- Commit, push, merge to `main`, or rewrite history unless the user explicitly asks.
- Add dependencies without updating `requirements.txt` and [docs/02_TECH_STACK.md](docs/02_TECH_STACK.md).
- Make a significant architectural choice (DB, migrations tool, LLM provider, vector store, frontend stack, hosting) without an ADR. Propose it as `Proposed` and let the owner accept it.
- "Fix" known issues opportunistically in unrelated changes. Keep diffs focused and mention any issue you noticed.
- Mark a Proposed ADR as Accepted, or describe a proposal as a decision. Only the owner accepts decisions.

### Ask the user first
Anything listed as `UNKNOWN` in [docs/00_OVERVIEW.md § Open questions](docs/00_OVERVIEW.md#open-questions-unknown-owner-input-needed), changes to models or schemas, public API contract changes, deleting files, installing or upgrading dependencies, and anything that calls external paid services. Calling the free public ABS API for a read-only check is fine; say that you did.

## 5. Documentation obligations

When your change affects them, update these in the **same** change:

| If you change… | Update |
|---|---|
| An endpoint | [05_API](docs/05_API.md), and [09_FEATURES](docs/09_FEATURES.md) if behaviour or acceptance changes |
| A model or schema | [04_DATABASE](docs/04_DATABASE.md) (regenerate the DDL section) |
| Ingestion, client or transformer | [06_DATA_PIPELINE](docs/06_DATA_PIPELINE.md) |
| Dependencies or tooling | [02_TECH_STACK](docs/02_TECH_STACK.md), [12_SETUP](docs/12_SETUP.md) |
| Tests | [11_TESTING](docs/11_TESTING.md) (refresh "last verified run" with the real output and date) |
| A bug found or fixed | [14_KNOWN_ISSUES](docs/14_KNOWN_ISSUES.md) (fixed → move to *Resolved* with the commit hash) |
| Anything user-visible | [15_CHANGELOG](docs/15_CHANGELOG.md) under `[Unreleased]` |
| A significant decision | New ADR in [docs/adr/](docs/adr/README.md) |
| Feature status (planned → implemented) | Status tags in [00_OVERVIEW](docs/00_OVERVIEW.md#status-snapshot-2026-12-13) and the owning doc |

Each topic has one owning document. Link to it; don't copy content between docs.

## 6. Definition of done
- [ ] Git state was inspected before editing. No pre-existing user changes were overwritten or discarded.
- [ ] Code follows §4. The diff is focused. No public API contract changed without approval.
- [ ] `python -m pytest` passes. The real summary line is reported.
- [ ] New behaviour is covered by tests, including a failure path.
- [ ] Docs updated per §5. Status tags are accurate.
- [ ] No secrets in the diff. `.env` untouched.
- [ ] Discovered but unrelated issues are reported, not fixed.
- [ ] Commit message (only if asked to commit) uses a conventional prefix: `feat:`, `fix:`, `docs:`, `test:`, `refactor:`, `chore:`.

## 7. Current priorities

The authoritative list is [docs/08_ROADMAP.md §3](docs/08_ROADMAP.md#3-immediate-next-steps-proposed) (proposed, not yet approved by the owner). In short: commit the Phase-1 work, decouple tests from `DATABASE_URL`, settle observation identity (ADR-0007, owner decision) and fix the transformer (KI-005/006), add Alembic, add CI, then build the ingestion pipeline. Do not start work on anything there without a user request.
