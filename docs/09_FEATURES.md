# 09 — Feature Specifications

Related: [01 Requirements](01_PRODUCT_VISION.md#3-functional-requirements) · [05 API](05_API.md) · [08 Roadmap](08_ROADMAP.md) · [11 Testing](11_TESTING.md)

> Status tags are defined in [00_OVERVIEW](00_OVERVIEW.md#status-legend). Endpoint request/response details live in [05_API](05_API.md); this file covers purpose, behaviour, acceptance criteria and gaps.

| ID | Feature | Status | Requirements |
|---|---|---|---|
| F-001 | Service liveness | `IMPLEMENTED · COMMITTED` | FR-01 |
| F-002 | ABS data proxy | `IMPLEMENTED · COMMITTED` | FR-02, FR-03 |
| F-003 | Data-source registry | `IMPLEMENTED · UNCOMMITTED` | FR-04 |
| F-004 | Database health | `IMPLEMENTED · UNCOMMITTED` | FR-05 |
| F-005 | SDMX-JSON transformation | `IMPLEMENTED · UNCOMMITTED` | FR-06 |
| F-006 | Ingestion pipeline | `PLANNED` | FR-07, FR-08 |
| F-007 | Indicator & observation query API | `PLANNED` | FR-09 |
| F-008 | AI research briefs | `PLANNED` | FR-10 |

---

## F-001 Service liveness
- **Status:** `IMPLEMENTED · COMMITTED` (on `main` since `736a093`).
- **Behaviour:** `GET /health` → `{"status": "healthy"}`. `GET /` → welcome message.
- **Acceptance:** returns 200 with the exact body. ✔ `tests/unit/test_health.py`.
- **Gap:** importing the app requires `DATABASE_URL` ([KI-001](14_KNOWN_ISSUES.md#ki-001)). As a result, liveness depends on DB configuration (not on DB availability).

## F-002 ABS data proxy
- **Status:** `IMPLEMENTED · COMMITTED` (`56a9dde`). Raw passthrough; **stores nothing**.
- **Behaviour:** fetches raw SDMX-JSON for a dataflow, key and period range. Maps timeout → 504 and other failures → 502. See [05 API](05_API.md#get-apiv1absdatadataflowdata_key).
- **Acceptance:**
  - success returns the upstream JSON ✔ (service test)
  - upstream 5xx raises `ABSAPIError` ✔ (service test)
  - timeout raises `ABSAPITimeoutError` ✔ (service test)
  - HTTP-level mapping 502/504: **not tested** at the route level
- **Gaps:** no period validation, no retries or caching, untransformed output ([KI-016](14_KNOWN_ISSUES.md#ki-016)).

## F-003 Data-source registry
- **Status:** `IMPLEMENTED · UNCOMMITTED`.
- **Behaviour:** create a source (unique name, valid HTTP URL) and list all sources.
- **Acceptance (derived from code; untested):** 201 on create; 409 on duplicate name; 422 on invalid URL; list returns every row.
- **Gaps:** oversize input → 500 ([KI-003](14_KNOWN_ISSUES.md#ki-003)); no update/delete; no auth ([KI-020](14_KNOWN_ISSUES.md#ki-020)); registry not used by the ABS client ([KI-007](14_KNOWN_ISSUES.md#ki-007)); **no tests**.

## F-004 Database health
- **Status:** `IMPLEMENTED · UNCOMMITTED`.
- **Behaviour:** `SELECT 1` → 200 when connected.
- **Gap:** DB down → unhandled 500 rather than a structured 503 ([KI-002](14_KNOWN_ISSUES.md#ki-002)); no tests.

## F-005 SDMX-JSON transformation
- **Status:** `IMPLEMENTED · UNCOMMITTED`. A library function, not exposed or invoked.
- **Behaviour:** see [06 §4](06_DATA_PIPELINE.md#4-transform-abs_transformertransform_abs_response).
- **Acceptance:** 2 series × 2 periods → 4 records with correct geography, period and value ✔ `tests/unit/test_abs_transformer.py`.
- **Gaps:** hard-coded dimension names ([KI-006](14_KNOWN_ISSUES.md#ki-006)); null values conflict with schema ([KI-005](14_KNOWN_ISSUES.md#ki-005)); observation attributes ignored; error paths untested.

## F-006 Ingestion pipeline (planned)
- **Status:** `PLANNED` (models exist; design `PROPOSED` in [06 §5](06_DATA_PIPELINE.md#5-planned-ingestion-pipeline)).
- **Proposed acceptance criteria:**
  1. Ingesting a dataflow creates an `ingestion_runs` row moving `running → succeeded|failed`, with `completed_at` and `records_processed` set.
  2. Indicators are upserted on an identity that includes the dataflow, e.g. `(source_id, dataset_code, code)`, because measure codes are only unique within a dataflow (ADR-0007, Proposed).
  3. Observations are upserted on a **stable** series identity plus period. The current `(indicator_id, series_key, period)` key is unsafe ([KI-006](14_KNOWN_ISSUES.md#ki-006)); the identity is pending [ADR-0007](adr/0007-observation-identity-and-provenance.md) (Proposed). Running twice leaves row counts and values unchanged.
  4. An upstream failure marks the run `failed` and writes no partial observations (single transaction), or the owner chooses a partial-commit strategy and documents it.
  5. Unit tests with a fixture SDMX payload, and an integration test against a test database.
  6. Each observation is linked to the ingestion run that wrote it, and the run records its request parameters (ADR-0007).

## F-007 Indicator & observation query API (planned)
- **Status:** `PLANNED`. Endpoints are `PROPOSED` in [05 §3](05_API.md#3-planned-endpoints-proposed-not-implemented).
- **Proposed acceptance:** filter by indicator, geography and period range; results sorted by period; paginated; values serialised without float loss (e.g. as strings or with fixed decimals; an owner decision).

## F-008 AI research briefs (planned)
- **Status:** `PLANNED` (owner brief). Design `PROPOSED` in [07_AI_RAG](07_AI_RAG.md).
- **Blocked on:** F-006, F-007, Q2 (brief definition), Q5 (provider choice).
- **Proposed acceptance:** every number in a brief traces to stored observations; citations included; generation is reproducible from the stored facts.
