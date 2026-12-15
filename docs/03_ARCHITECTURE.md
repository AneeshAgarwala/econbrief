# 03 — System Architecture

Related: [02 Tech stack](02_TECH_STACK.md) · [04 Database](04_DATABASE.md) · [05 API](05_API.md) · [06 Data pipeline](06_DATA_PIPELINE.md) · [07 AI/RAG](07_AI_RAG.md)

> Status tags are defined in [00_OVERVIEW](00_OVERVIEW.md#status-legend).

## 1. Shape of the system today

EconBrief is a single FastAPI process (a monolith) with one external dependency (the ABS Data API) and one datastore (PostgreSQL). There is no frontend, worker, scheduler, cache or queue.

In the diagram below, components without a label are `IMPLEMENTED · COMMITTED`. Labels mark the exceptions.

```mermaid
flowchart LR
    Client["HTTP client<br/>(browser /docs, curl)"]
    subgraph App["FastAPI app — backend/app/main.py"]
        direction TB
        R1["api/abs.py<br/>/api/v1/abs"]
        R2["api/data_sources.py<br/>/api/v1/sources"]
        R3["api/database.py<br/>/api/v1/database"]
        R0["main.py<br/>/ and /health"]
        S1["services/abs_client.py"]
        S2["services/abs_transformer.py<br/>(not called by anything)"]
        SC["schemas/data_source.py"]
        M["models/*<br/>SQLAlchemy ORM<br/>(observations, runs: never written)"]
        DB["db/database.py<br/>engine · SessionLocal · Base<br/>get_db"]
    end
    ABS[("ABS Data API<br/>data.api.abs.gov.au/rest")]
    PG[("PostgreSQL<br/>econbrief")]

    Client --> R0 & R1 & R2 & R3
    R1 --> S1 --> ABS
    R2 --> SC
    R2 --> M
    R2 --> DB
    R3 --> DB
    M --> DB --> PG
    S1 -.->|"future: feeds transformer in ingestion"| S2
```

### 1.1 Two data paths: the ABS proxy today, ingestion later

The system has two different ways of handling ABS data. Only the first exists.

| | **ABS proxy**: `IMPLEMENTED · COMMITTED` | **Ingestion pipeline**: `PLANNED` (design `PROPOSED`) |
|---|---|---|
| Trigger | A client calls `GET /api/v1/abs/data/...` | A CLI, API call or schedule (not built) |
| Steps | Fetch → wrap → return | Fetch → retain raw → transform → validate → persist → record run |
| Transformer | **Not used.** The response is raw SDMX-JSON | Used, after the fixes in [KI-005](14_KNOWN_ISSUES.md#ki-005)/[KI-006](14_KNOWN_ISSUES.md#ki-006) |
| Database | **Not touched.** The proxy never opens a session | Writes `indicators`, `observations`, `ingestion_runs` |
| Output | The upstream payload, once, to the caller | Queryable, deduplicated, traceable observations |
| Owning doc | [05 API](05_API.md#get-apiv1absdatadataflowdata_key) | [06 §5](06_DATA_PIPELINE.md#5-planned-ingestion-pipeline), [ADR-0007](adr/0007-observation-identity-and-provenance.md) |

> **The current ABS proxy does not persist observations.** No code path writes to `observations`, `indicators` or `ingestion_runs` today. Calling the proxy leaves the database unchanged. Rows in `indicators` can only come from manual inserts.

## 2. Code layout (actual)

Repository status of each file as of 2026-12-15. "Modified" means a committed file with uncommitted changes. Commits after `01440a3` are local and not yet pushed.

```
backend/
  __init__.py                 COMMITTED     makes `backend` a regular package (67bd680)
  app/
    main.py                   COMMITTED     creates the module-level `app`, registers routers
    api/                      HTTP layer: FastAPI routers, HTTP error mapping
      abs.py                  COMMITTED
      data_sources.py         COMMITTED (67bd680)
      database.py             COMMITTED (67bd680)
    services/                 Integration / domain logic, no FastAPI imports
      abs_client.py           COMMITTED
      abs_transformer.py      COMMITTED (df201b0; hardening c43d026)
    schemas/                  Pydantic request/response models
      data_source.py          COMMITTED (67bd680)
    models/                   COMMITTED     SQLAlchemy ORM models (one table per file)
    db/database.py            COMMITTED     get_db added in 67bd680
scripts/                      run as modules from repo root (see 12_SETUP)
tests/conftest.py             COMMITTED     test-only DATABASE_URL, in-memory SQLite fixtures (423c25b)
tests/unit/                   COMMITTED     pytest unit tests
tests/fixtures/abs/           COMMITTED     real ABS SDMX-JSON responses (c43d026)
frontend/                     UNTRACKED     empty local folder; absent from clones (frontend is PLANNED)
docs/                         this documentation (COMMITTED)
```

## 3. Layering rules

These come from [ADR-0003](adr/0003-separate-service-and-api-layers.md) and the code as it stands:

```mermaid
flowchart TD
    API["api/ (routers)"] --> SVC["services/"]
    API --> SCH["schemas/"]
    API --> MOD["models/"]
    API --> DBL["db/"]
    SVC -.->|"not yet, PLANNED for ingestion"| MOD
    MOD --> DBL
```

| Layer | Responsibility | Must not | Current contents |
|---|---|---|---|
| `main.py` | Create the app; register routers with prefix and tags | Contain business logic | `/`, `/health`, three routers |
| `api/` (routers) | HTTP concerns: parse and validate input, call services or the session, map domain exceptions to status codes, shape responses | Make outbound HTTP calls directly | `abs.py`, `data_sources.py`, `database.py` |
| `services/` | Talk to external systems; transform provider data; raise domain exceptions | Import FastAPI or know about HTTP status codes | `abs_client.py`, `abs_transformer.py` |
| `schemas/` | Pydantic contracts for request and response bodies (the public API shape) | Touch the DB | `data_source.py` |
| `models/` | ORM table definitions and relationships (the storage shape) | Contain request logic | 4 models |
| `db/` | Engine, session factory, `Base`, the `get_db` dependency | Know about specific tables | `database.py` |
| `scripts/` | Developer utilities that reuse `services/` and `db/` | Be imported by the app | 3 scripts |

- **Routers** map domain exceptions to HTTP status codes: `ABSAPITimeoutError` → 504, `ABSAPIError` → 502, `IntegrityError` → 409.
- **Services** have no FastAPI dependency. They raise domain exceptions: `ABSAPIError` from the client; `ValueError` from the transformer (as committed it can also leak `KeyError` or `IndexError`; the hardening in `c43d026` removes those; see §7).
- **Observed deviation:** `api/data_sources.py` queries the ORM directly. There is no repository or service layer for persistence yet. This is acceptable at the current size, but [10_CODING_STANDARDS](10_CODING_STANDARDS.md#3-proposed-standards) proposes moving persistence into services once ingestion arrives.

## 4. Request flows

### 4.1 ABS proxy: `IMPLEMENTED`

```mermaid
sequenceDiagram
    autonumber
    participant C as Client
    participant R as api/abs.py
    participant S as services/abs_client.py
    participant A as ABS Data API
    C->>R: GET /api/v1/abs/data/{dataflow}/{data_key}?start_period&end_period
    R->>S: fetch_abs_data(...)
    S->>A: GET /rest/data/{dataflow}/{data_key}?format=jsondata (timeout 20s)
    alt 2xx + valid JSON
        A-->>S: SDMX-JSON
        S-->>R: dict
        R-->>C: 200 {source, dataflow, data}
    else timeout
        S-->>R: ABSAPITimeoutError
        R-->>C: 504
    else HTTP error / connection error / invalid JSON
        S-->>R: ABSAPIError
        R-->>C: 502
    end
```

The response body is the **raw SDMX-JSON**, wrapped and passed through unchanged. The transformer is not applied here, and nothing is written to the database.

### 4.2 Create data source: `IMPLEMENTED · COMMITTED`

```mermaid
sequenceDiagram
    autonumber
    participant C as Client
    participant R as api/data_sources.py
    participant D as get_db (Session)
    participant P as PostgreSQL
    C->>R: POST /api/v1/sources/ {name, base_url}
    Note over R: Pydantic validates base_url as HttpUrl (422 on failure)
    R->>D: add + commit
    D->>P: INSERT data_sources
    alt unique name violation
        P-->>R: IntegrityError
        R-->>C: 409
    else other DB error (e.g. name > 100 chars, DB down)
        R-->>C: 500 (unhandled, see KI-002 and KI-003)
    else ok
        R-->>C: 201 {id, name, base_url}
    end
```

## 5. Configuration and startup

- `backend/app/db/database.py` calls `load_dotenv()` and reads `DATABASE_URL` **at import time**. If it is missing it raises `RuntimeError`. Because `main.py` imports the DB-backed routers, **the whole app (and `tests/unit/test_health.py`) fails to import without `DATABASE_URL`**. This was verified ([KI-001](14_KNOWN_ISSUES.md#ki-001)).
- The engine is created with `pool_pre_ping=True`. Connections are lazy, so the app starts even when Postgres is down; DB endpoints then return 500 ([KI-002](14_KNOWN_ISSUES.md#ki-002)).
- The ABS base URL is a hard-coded constant (`BASE_URL` in `abs_client.py`). The `data_sources.base_url` column is **not** read by the client ([KI-007](14_KNOWN_ISSUES.md#ki-007)).
- There are no lifespan hooks, middleware, CORS configuration, logging configuration or auth.

## 6. Target architecture (`PROPOSED`)

This shows how the planned pieces would attach. It is a proposal, not an accepted design. See [06](06_DATA_PIPELINE.md#5-planned-ingestion-pipeline), [07](07_AI_RAG.md) and [13](13_DEPLOYMENT.md). Solid boxes exist today; dashed boxes do not.

```mermaid
flowchart LR
    FE["Frontend<br/>PLANNED, stack UNKNOWN"]:::planned --> API["FastAPI API<br/>IMPLEMENTED"]:::done
    SCHED["Scheduler / CLI trigger<br/>PROPOSED"]:::planned --> ING["Ingestion service<br/>client → transformer → upsert<br/>PLANNED"]:::planned
    ING --> PG[("PostgreSQL<br/>IMPLEMENTED")]:::done
    ING --> ABS[("ABS IMPLEMENTED,<br/>future providers PLANNED")]:::done
    API --> PG
    API --> BRIEF["Brief generator (RAG)<br/>PLANNED, design PROPOSED"]:::planned
    BRIEF --> PG
    BRIEF --> LLM[("LLM provider<br/>UNKNOWN")]:::planned
    classDef done fill:#d4edda,stroke:#2e7d32;
    classDef planned fill:#fff,stroke:#888,stroke-dasharray:4 3;
```

## 7. Failure boundaries

Where each failure is detected and what happens today. "Verified" means it was exercised by running code (2026-12-13/15). "Inspection" means it was read from the code but not exercised. The *Planned ingestion* column is `PROPOSED` behaviour; no ingestion code exists. Status codes per endpoint are owned by [05_API](05_API.md).

| Failure | Detected in | Current behaviour | Evidence | Planned ingestion (`PROPOSED`) |
|---|---|---|---|---|
| **ABS API unavailable**: DNS failure, connection refused | `abs_client`: `httpx.RequestError` → `ABSAPIError("Could not connect…")` | Proxy returns **502** | Inspection (no test) | Run marked `failed` with the error; no observations written; retry with backoff |
| **ABS API slow** | `abs_client`: `httpx.TimeoutException` (20 s) → `ABSAPITimeoutError` | Proxy returns **504** | Unit test (service level) | Same as above |
| **ABS returns HTTP error** (4xx/5xx) | `abs_client`: `raise_for_status` → `ABSAPIError("…HTTP <code>.")` | Proxy returns **502**. The upstream body is discarded. A client mistake such as an unknown dataflow or key (an upstream 4xx) is also reported as 502 ([KI-016](14_KNOWN_ISSUES.md#ki-016)) | Unit test for 503; 4xx by inspection | Distinguish 4xx (configuration error, don't retry) from 5xx (transient, retry) |
| **ABS returns malformed data**: not JSON | `abs_client`: `response.json()` → `ValueError` → `ABSAPIError` | Proxy returns **502** | Inspection | Run `failed`; keep the raw body for diagnosis |
| **ABS returns JSON that isn't the expected SDMX shape** | Nowhere in the proxy | Proxy returns **200** and passes it through. ABS responses also carry a top-level `errors` array, which the proxy ignores | Inspection; `errors` key observed in a live response 2026-12-15 | Validated by the transformer; see next row |
| **Transformation fails** | `abs_transformer`: `ValueError` (no datasets, wrong observation dimension, malformed series key, out-of-range dimension/time/attribute index, bad value). As committed (`df201b0`) it also raised `KeyError` (no `MEASURE`/`REGION`/`FREQ`) and `IndexError` (short key); the 2026-12-15 hardening (`c43d026`) returns `None` fields for absent dimensions and turns the rest into `ValueError` | **Not on any request path today.** The transformer is not called by the app | Unit tests on real ABS fixtures (`tests/unit/test_abs_transformer_fixtures.py`) | Catch every exception at the ingestion boundary; run `failed`; no partial writes |
| **PostgreSQL unavailable** | First query on a session (engine is lazy, `pool_pre_ping=True`) | App still starts. `/`, `/health` and the ABS proxy keep working. `/api/v1/database/health` and `/api/v1/sources/` return unhandled **500** ([KI-002](14_KNOWN_ISSUES.md#ki-002)) | Verified | Ingestion aborts before fetching; nothing to roll back |
| **`DATABASE_URL` not set** | Import of `db/database.py` | **App fails to import**, so nothing is served ([KI-001](14_KNOWN_ISSUES.md#ki-001)). Tests are unaffected: `tests/conftest.py` sets a test-only URL | Verified | — |
| **Database persistence fails** | `api/data_sources.py` on `commit()` | Unique violation → `rollback()` → **409**. Other DB errors (e.g. value too long) → unhandled **500**. The session is closed by `get_db`, so nothing is written | Verified (409 path by inspection; oversize → 500 with no row written) | Data in one transaction per run: any error rolls back all observations. The run row is written in its own transaction so the failure stays recorded |

Two gaps stand out at the boundaries: no failure is logged anywhere (there is no logging configuration), and DB-unavailable is not distinguishable from a crash.

## 8. Data lifecycle: from external source to research brief

The **intended** end-to-end path. Only the first steps exist. Step status uses the [legend](00_OVERVIEW.md#status-legend). Design details are in [06 §5](06_DATA_PIPELINE.md#5-planned-ingestion-pipeline) (ingestion), [ADR-0007](adr/0007-observation-identity-and-provenance.md) (identity and provenance, Proposed) and [07](07_AI_RAG.md) (briefs).

```mermaid
flowchart TB
    SRC[("1. External source<br/>ABS SDMX API<br/>other providers PLANNED")]:::done
    FETCH["2. Fetch<br/>abs_client.fetch_abs_data<br/>IMPLEMENTED"]:::done
    RAW["3. Retain raw payload + request metadata<br/>(provider, dataflow, key, periods, retrieved_at)<br/>PROPOSED"]:::planned
    TRANS["4. Transform to flat records<br/>abs_transformer<br/>IMPLEMENTED, not wired"]:::partial
    VAL["5. Validate and normalise<br/>stable series identity, units, nulls<br/>PROPOSED"]:::planned
    PERS["6. Persist idempotently in one transaction<br/>series + observations linked to ingestion run<br/>PLANNED"]:::planned
    QUERY["7. Query API<br/>indicators, observations<br/>PLANNED"]:::planned
    FACTS["8. Deterministic fact computation<br/>PROPOSED"]:::planned
    BRIEF["9. Brief generation (LLM)<br/>PLANNED, design PROPOSED"]:::planned
    OUT["10. Brief with citations<br/>→ observations → run → raw payload"]:::planned

    SRC --> FETCH --> RAW --> TRANS --> VAL --> PERS --> QUERY --> FACTS --> BRIEF --> OUT
    FETCH -.->|"today: proxy returns raw SDMX, nothing stored"| PROXY["Client of /api/v1/abs<br/>IMPLEMENTED"]:::done

    classDef done fill:#d4edda,stroke:#2e7d32;
    classDef partial fill:#fff3cd,stroke:#b8860b;
    classDef planned fill:#fff,stroke:#888,stroke-dasharray:4 3;
```

Two properties keep this path credible. Both are `PROPOSED` and need owner approval ([ADR-0007](adr/0007-observation-identity-and-provenance.md)):
- **Traceability:** every number in a brief can be followed back to an observation, the ingestion run that wrote it, and the raw payload that run fetched.
- **Reproducibility:** with the raw payload retained, any transformation can be re-run after a bug fix without re-fetching from the provider, which may have revised the data in the meantime.
