# 02 — Technical Stack

Related: [03 Architecture](03_ARCHITECTURE.md) · [12 Setup](12_SETUP.md) · [ADRs](adr/README.md)

> Status tags are defined in [00_OVERVIEW](00_OVERVIEW.md#status-legend). This document uses two kinds of label:
> - **Implementation status** says whether the code uses the technology (`IMPLEMENTED`, `PROPOSED`, `UNKNOWN`).
> - **Decision status** says how firmly the choice is made: *Accepted (recorded)*, *Accepted in code, rationale unconfirmed*, *Proposed*, or *Unknown*. See §4.

## 1. Versions

### 1.1 Supported versions (declared): none

The repository does **not** declare any supported version:
- There is no `pyproject.toml`, `setup.py`/`setup.cfg`, `.python-version`, `runtime.txt`, lock file or constraints file. `requirements.txt` is the only dependency manifest.
- `requirements.txt` lists eight top-level packages **without version pins** ([KI-012](14_KNOWN_ISSUES.md#ki-012)). Every fresh `pip install -r requirements.txt` resolves to whatever is newest *and* compatible with the interpreter in use. Two developers, or a developer and CI, can therefore end up with different versions.
- No PostgreSQL version is stated anywhere.

Choosing supported versions is an owner decision ([Q8](00_OVERVIEW.md#open-questions-unknown-owner-input-needed)). This document does not pick versions.

### 1.2 Python: what can and cannot be established

| Fact | Evidence |
|---|---|
| **No officially supported Python version** | Nothing declares one (see §1.1) |
| The project's own code needs **≥ 3.10** | `Mapped[datetime \| None]` and `Mapped[str \| None]` in the models use PEP 604 union syntax, which is evaluated at import time |
| The **currently installed** FastAPI, Starlette, SQLAlchemy and Uvicorn releases declare `Requires-Python >=3.11` | Package metadata in `.venv`, read 2026-12-15. Pydantic, HTTPX, psycopg, pytest and python-dotenv declare `>=3.10` |
| The only interpreter the code has been run on is **3.14.10** | Local `.venv`, where the tests pass ([11](11_TESTING.md#2-last-verified-run)) |

On Python 3.10, pip would resolve *older* releases of those packages rather than fail. That combination has never been tested. In practice: **3.14.10 is the only verified version; ≥ 3.11 is the floor for the dependency versions observed; 3.10 is the theoretical floor for the code itself.**

### 1.3 Observed local environment (not a reproducible specification)

The versions below come from `pip freeze` in the local `.venv`, re-checked on 2026-12-15. **`pip freeze` reports what happens to be installed on one machine.** It does not show what `requirements.txt` would install tomorrow or elsewhere. Treat these as a record of the environment in which the tests last passed, not as supported versions.

| Component | Declared in | Observed version |
|---|---|---|
| Python | nowhere (`UNKNOWN`, Q8) | 3.14.10 |
| FastAPI | `requirements.txt` (unpinned) | 0.168.0 |
| ↳ Starlette (via FastAPI) | transitive | 1.10.0 |
| Uvicorn (`[standard]`) | `requirements.txt` (unpinned) | 0.56.0 |
| HTTPX | `requirements.txt` (unpinned) | 0.29.0 |
| Pydantic | `requirements.txt` (unpinned) | 2.14.4 (pydantic-core 2.50.5) |
| SQLAlchemy | `requirements.txt` (unpinned) | 2.1.10 |
| psycopg (`[binary]`, v3) | `requirements.txt` (unpinned) | 3.3.10 (psycopg-binary 3.3.10) |
| python-dotenv | `requirements.txt` (unpinned) | 1.2.4 |
| pytest | `requirements.txt` (unpinned) | 9.2.0 |
| PostgreSQL server | nowhere (`UNKNOWN`, Q8) | 18.7 (local instance, via `SELECT version()` on 2026-12-13) |

Notable transitive packages in the same environment:
- `opentelemetry-api` 1.46.1 and `annotated-doc` 0.0.7 are required by this FastAPI release.
- `tzdata` is required by psycopg on Windows.
- `httptools`, `watchfiles`, `websockets` and `PyYAML` come from `uvicorn[standard]`.
- `anyio`, `httpcore`, `h11` and `certifi` come from HTTPX and Starlette.

The test-only dependency `pytest` is mixed into the runtime list ([KI-012](14_KNOWN_ISSUES.md#ki-012)).

The schema uses only long-standing PostgreSQL features (`SERIAL`, `NUMERIC`, `TIMESTAMP WITH TIME ZONE`, unique and foreign-key constraints). That suggests, **but does not verify**, that older PostgreSQL versions would work.

## 2. Technology choices, rationale and alternatives

**Rationale provenance.** "Recorded" means the owner wrote the reason (originally in `docs/decisions.md`, now ADR-0001…0003; the original file was removed and remains in history at `01440a3`). "Not recorded" means the reasons shown are the usual arguments for this choice and need owner confirmation. Do not quote them as the owner's reasoning.

### FastAPI (web framework): `IMPLEMENTED`
- **Role:** declares routes, resolves dependencies (`Depends(get_db)`), validates inputs through Pydantic, serialises responses (`response_model`), and generates OpenAPI at `/docs`.
- **Rationale (recorded, [ADR-0001](adr/0001-backend-framework-fastapi.md)):** automatic OpenAPI docs, Pydantic validation, Python ecosystem, async support.
- **Alternatives:** Flask (simpler, but validation and docs are add-ons); Django + DRF (batteries-included ORM and admin, heavier); Litestar (similar model, smaller community).
- **Note:** every endpoint is currently a synchronous `def`. FastAPI runs these in a threadpool, so the async capability that was part of the recorded rationale is not used yet.

### HTTPX (outbound HTTP): `IMPLEMENTED`
- **Role:** the only outbound network client. `services/abs_client.py` uses it to call the ABS API with a 20 s timeout. FastAPI's `TestClient` also uses it in tests.
- **Rationale (recorded, [ADR-0002](adr/0002-external-api-client-httpx.md)):** timeouts, exception hierarchy, sync and async in one library.
- **Alternatives:** `requests` (sync only), `aiohttp` (async only), `urllib3` (lower level).

### PostgreSQL (database): `IMPLEMENTED`
- **Role:** stores the source registry today. The `indicators`, `observations` and `ingestion_runs` tables exist but nothing writes to them yet ([04](04_DATABASE.md)).
- **Rationale: not recorded** ([ADR-0004](adr/0004-postgresql-and-sqlalchemy.md), Q9). Usual arguments: exact `NUMERIC` type, robust constraints, mature tooling, and the `pgvector` extension as an option for a future RAG store ([07](07_AI_RAG.md)).
- **Alternatives:** SQLite (zero-ops, weaker concurrency); DuckDB (excellent for analytics, not an OLTP server); a time-series database such as TimescaleDB (which is itself a Postgres extension).

### SQLAlchemy 2.x ORM (typed `Mapped[...]`): `IMPLEMENTED`
- **Role:** maps the four tables to Python classes, provides the `Session` used by DB endpoints, and generates DDL through `create_all` ([ADR-0006](adr/0006-schema-management-create-all.md)).
- **Rationale: not recorded** ([ADR-0004](adr/0004-postgresql-and-sqlalchemy.md)). Usual arguments: the de-facto Python ORM, typed 2.0 API, works with any backend.
- **Alternatives:** SQLModel (Pydantic + SQLAlchemy hybrid); raw SQL via psycopg; Django ORM (would require Django).
- **Gotcha:** with `Mapped[str]` and no explicit `nullable=`, SQLAlchemy creates a `NOT NULL` column ([KI-004](14_KNOWN_ISSUES.md#ki-004)).

### psycopg 3 (Postgres driver): `IMPLEMENTED`
- **Role:** the DB-API driver underneath SQLAlchemy. It is selected by the `postgresql+psycopg://` scheme in `.env.example`.
- Rationale not recorded. Alternatives: psycopg2 (legacy), asyncpg (async only).

### Pydantic v2 (validation and serialisation): `IMPLEMENTED`
- **Role:** FastAPI uses it for path and query validation in the committed ABS router. Explicit request/response schemas exist only in `backend/app/schemas/data_source.py` (`COMMITTED`, `67bd680`).
- It ships with FastAPI, so there was no real alternative within this stack.

### python-dotenv (configuration): `IMPLEMENTED`
- **Role:** loads `.env` into the process environment when `backend/app/db/database.py` is imported. This is how `DATABASE_URL` reaches SQLAlchemy.
- Alternative: `pydantic-settings` (typed, validated settings), `PROPOSED` in [10](10_CODING_STANDARDS.md#3-proposed-standards).

### pytest (testing): `IMPLEMENTED`
- **Role:** runs the unit tests in `tests/unit/`. It is configured in `pytest.ini` (`COMMITTED`, `67bd680`) with `pythonpath = .` and `testpaths = tests`.
- Alternative: unittest.

### Uvicorn (ASGI server): `IMPLEMENTED` (dependency only)
- **Role:** the process that accepts HTTP connections and hands requests to the FastAPI app. There is no run script; `python -m uvicorn backend.app.main:app` was verified to start ([12](12_SETUP.md#3-run-the-api)).
- Alternatives: Hypercorn, Gunicorn with Uvicorn workers (for production).

## 3. How the stack fits together at runtime

The roles above, in the order a request meets them. Component status follows [03_ARCHITECTURE](03_ARCHITECTURE.md), which owns the full request flows and failure handling.

```mermaid
flowchart LR
    subgraph Import["At import / startup"]
        DOT["python-dotenv<br/>loads .env"] --> ENG["SQLAlchemy create_engine<br/>(no connection yet)"]
    end
    REQ["HTTP request"] --> UV["Uvicorn<br/>(ASGI server)"]
    UV --> FA["FastAPI / Starlette<br/>routing"]
    FA --> PYD["Pydantic<br/>validate path, query, body<br/>(422 on failure)"]
    PYD --> H["Route handler (api/)"]
    H -->|"ABS proxy"| SVC["services/abs_client.py"] --> HX["HTTPX"] --> ABS[("ABS Data API")]
    H -->|"DB endpoints"| SES["Depends(get_db)<br/>SQLAlchemy Session"] --> PSY["psycopg 3"] --> PG[("PostgreSQL")]
    H --> OUT["Pydantic response_model<br/>→ JSON"]
```

| Step | Technology | What happens |
|---|---|---|
| Import | python-dotenv, SQLAlchemy | `.env` is loaded and the engine is configured. A missing `DATABASE_URL` stops the import ([KI-001](14_KNOWN_ISSUES.md#ki-001)) |
| Accept | Uvicorn | Parses the HTTP request and calls the ASGI app |
| Route | FastAPI / Starlette | Matches the path (e.g. `/api/v1/abs/data/{dataflow}/{data_key}`) |
| Validate | Pydantic | Required query params, `HttpUrl` in request bodies. Failure → 422 |
| Handle | Application code | Router calls a service (ABS) or uses a DB session |
| Outbound | HTTPX | GET to ABS with a 20 s timeout. Errors are mapped to domain exceptions |
| Persist | SQLAlchemy → psycopg → PostgreSQL | The session is opened per request by `get_db` and closed afterwards |
| Respond | Pydantic / FastAPI | Serialises to JSON (`response_model` where declared) |
| Test | pytest + `TestClient` (HTTPX-based) | In-process requests, with no server or network |

## 4. Decision status summary

| Technology / area | Implementation | Decision status | Provenance |
|---|---|---|---|
| FastAPI | `IMPLEMENTED` | Accepted (recorded) | [ADR-0001](adr/0001-backend-framework-fastapi.md) |
| HTTPX | `IMPLEMENTED` | Accepted (recorded) | [ADR-0002](adr/0002-external-api-client-httpx.md) |
| Service/API layering | `IMPLEMENTED` | Accepted (recorded) | [ADR-0003](adr/0003-separate-service-and-api-layers.md) |
| PostgreSQL + SQLAlchemy + psycopg | `IMPLEMENTED` | Accepted in code, rationale unconfirmed | [ADR-0004](adr/0004-postgresql-and-sqlalchemy.md) |
| Observation storage model | `IMPLEMENTED` (schema only) | Accepted in code, rationale unconfirmed; revision proposed | [ADR-0005](adr/0005-observation-storage-model.md), [ADR-0007](adr/0007-observation-identity-and-provenance.md) (Proposed) |
| `create_all` schema management | `IMPLEMENTED` | Accepted as interim | [ADR-0006](adr/0006-schema-management-create-all.md) |
| Pydantic, python-dotenv, pytest, Uvicorn | `IMPLEMENTED` | Accepted in code, no ADR (low significance) | — |
| Schema migrations (e.g. Alembic) | `PROPOSED` | Proposed | [ADR-0006](adr/0006-schema-management-create-all.md) |
| Typed settings (`pydantic-settings`) | `PROPOSED` | Proposed | [10 §3](10_CODING_STANDARDS.md#3-proposed-standards) |
| Scheduler for ingestion | `PROPOSED` | Proposed | [06 §5](06_DATA_PIPELINE.md#5-planned-ingestion-pipeline) |
| Lint/format/type-check tooling | `PROPOSED` | Proposed | [10 §3](10_CODING_STANDARDS.md#3-proposed-standards) |
| CI, containerisation, hosting | `PROPOSED` | Proposed; hosting target unknown (Q6) | [13](13_DEPLOYMENT.md) |
| Frontend framework | `UNKNOWN` | Unknown (Q4) | [08](08_ROADMAP.md) |
| LLM, embeddings, vector store | `UNKNOWN` | Unknown (Q5); options proposed | [07](07_AI_RAG.md) |
| Supported Python / PostgreSQL versions | `UNKNOWN` | Unknown (Q8) | §1 |

"Proposed" items are suggestions in these docs. None has been accepted by the owner, and none is installed.
