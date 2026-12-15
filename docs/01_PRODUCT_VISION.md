# 01 — Product Vision & Requirements

Related: [00 Overview](00_OVERVIEW.md) · [08 Roadmap](08_ROADMAP.md) · [09 Features](09_FEATURES.md) · [07 AI/RAG](07_AI_RAG.md)

> Status tags are defined in [00_OVERVIEW](00_OVERVIEW.md#status-legend).

This document keeps three kinds of statement apart:
1. **Repository facts:** established by code, config or git (§1).
2. **Owner-stated goals:** from the owner's task briefs, not from code (§1.1).
3. **Open questions:** neither source answers them, so they stay open rather than being guessed (§2).

## 1. What the repository establishes

| Evidence | Source |
|---|---|
| Product name **EconBrief** | Repository name; `FastAPI(title="EconBrief API")` in `backend/app/main.py` |
| Self-description **"Economic Research Intelligence Platform"** | `backend/app/main.py` |
| The first data provider is the **Australian Bureau of Statistics** (ABS) | `backend/app/services/abs_client.py`, `backend/app/api/abs.py` |
| More providers are intended | DEC-003 ("easier integration of additional providers"), now [ADR-0003](adr/0003-separate-service-and-api-layers.md); the generic `data_sources` table |
| Data will be stored as time-series observations, with ingestion runs tracked | `backend/app/models/observation.py`, `ingestion_run.py` |
| A frontend may be intended (weak evidence) | An empty `frontend/` directory exists locally but is `UNTRACKED`: git does not track empty directories, so clones don't have it |
| Generated artefacts are anticipated | `.gitignore` excludes `data/` and `outputs/` |

**First worked example.** The only dataflow used in the code is ABS `RES_DWELL`, used in `scripts/inspect_abs_response.py` and mirrored in `tests/unit/test_abs_transformer.py`. Specifically, it uses measure `1`, **Number of Established House Transfers**, quarterly, for Greater Sydney (`1GSYD`) and Rest of NSW (`1RNSW`), 2020-Q1 to 2020-Q2. The measure name, regions and values were confirmed against the live ABS API on 2026-12-15. Full details, including what the response contains and what the transformer drops, are in [06 §2.1](06_DATA_PIPELINE.md#21-australian-bureau-of-statistics-abs-implemented-fetch-only). This is a development example, not a statement of product scope.

### 1.1 Owner-stated goals (from task briefs, not code)

| Goal | Source | Repository support |
|---|---|---|
| EconBrief is an "AI-powered economic research intelligence platform" | Owner's task briefs (2026-12-13, 2026-12-15) | Partial: the code says "Economic Research Intelligence Platform". **No AI code exists** ([07](07_AI_RAG.md)) |
| Generate research briefs using AI/RAG | Owner's documentation brief (2026-12-13) | None yet. `PLANNED` |

## 2. Vision statement (working draft: `UNKNOWN`, needs owner confirmation)

> *EconBrief collects official economic statistics, starting with the ABS, into a clean, queryable store. It then produces concise research briefs grounded in that data.*

The first half of this sentence describes intent the code supports: the schema exists, but **nothing stores data yet**. The second half ("research briefs") comes from the product name and the owner's AI/RAG brief. Its shape is unknown (see [Q2](00_OVERVIEW.md#open-questions-unknown-owner-input-needed)).

### Unknowns that block a firm vision
These are deliberately left open. Do not fill them in without owner input.
- **Target users and their job-to-be-done** (Q1).
- **Definition of a "brief"** (Q2): format, length, refresh cadence, citation requirements.
- **Success metrics.** None are recorded.
- **Scope boundaries.** For example: Australian data only, or international? Which providers and dataflows (Q3)?
- **Data revision policy.** Must briefs reproduce figures as originally published, or only the latest revised values? This shapes the storage model ([ADR-0007](adr/0007-observation-identity-and-provenance.md), Proposed).

## 3. Functional requirements

IDs are stable; link to them from features and issues. Status uses implementation status, plus repository status where the code exists ([legend](00_OVERVIEW.md#status-legend)).

| ID | Requirement | Status | Spec |
|---|---|---|---|
| FR-01 | Expose a liveness endpoint | `IMPLEMENTED · COMMITTED` (also on `main`) | [F-001](09_FEATURES.md#f-001-service-liveness) |
| FR-02 | Retrieve ABS data for a dataflow, data key and period range through the API (raw passthrough, not stored) | `IMPLEMENTED · COMMITTED` | [F-002](09_FEATURES.md#f-002-abs-data-proxy) |
| FR-03 | Map upstream ABS failures to meaningful HTTP errors (timeout → 504, other → 502) | `IMPLEMENTED · COMMITTED`. Upstream 4xx is also reported as 502 ([KI-016](14_KNOWN_ISSUES.md#ki-016)) | [F-002](09_FEATURES.md#f-002-abs-data-proxy) |
| FR-04 | Register and list data sources | `IMPLEMENTED · COMMITTED` | [F-003](09_FEATURES.md#f-003-data-source-registry) |
| FR-05 | Report database connectivity | `IMPLEMENTED · COMMITTED` | [F-004](09_FEATURES.md#f-004-database-health) |
| FR-06 | Convert ABS SDMX-JSON into flat observation records | `IMPLEMENTED · COMMITTED`. Library function only. Hardening (`c43d026`) keeps all dimensions and attributes; tested against five ABS dataflows only ([KI-006](14_KNOWN_ISSUES.md#ki-006)) | [F-005](09_FEATURES.md#f-005-sdmx-json-transformation) |
| FR-07 | Persist observations idempotently, linked to indicators and sources | `PLANNED`. The current unique key is unsafe for this ([KI-006](14_KNOWN_ISSUES.md#ki-006), [ADR-0007](adr/0007-observation-identity-and-provenance.md) Proposed) | [F-006](09_FEATURES.md#f-006-ingestion-pipeline-planned) |
| FR-08 | Record each ingestion run (start, end, status, record count) | `PLANNED`. The table exists; nothing writes to it | [F-006](09_FEATURES.md#f-006-ingestion-pipeline-planned) |
| FR-09 | Query stored indicators and observations through the API | `PLANNED` | [F-007](09_FEATURES.md#f-007-indicator--observation-query-api-planned) |
| FR-10 | Generate research briefs grounded in stored data, with citations | `PLANNED` (owner brief); design `PROPOSED` | [F-008](09_FEATURES.md#f-008-ai-research-briefs-planned), [07](07_AI_RAG.md) |
| FR-11 | User interface | `PLANNED` (stack `UNKNOWN`) | [08](08_ROADMAP.md) |
| FR-12 | Support more data providers beyond ABS | `PLANNED` | [06](06_DATA_PIPELINE.md) |

## 4. Non-functional requirements

| ID | Requirement | Current state |
|---|---|---|
| NFR-01 | **Upstream resilience.** Bounded wait on external APIs | `IMPLEMENTED · COMMITTED`: 20 s httpx timeout. No retries or backoff ([KI-016](14_KNOWN_ISSUES.md#ki-016)) |
| NFR-02 | **Numeric fidelity.** No float rounding of statistics | Partly met. `NUMERIC(20,6)` column and `Decimal` conversion in the transformer (both `COMMITTED`) avoid float error, but the column rounds beyond 6 decimal places ([ADR-0005 review](adr/0005-observation-storage-model.md#technical-review-2026-12-15)). The transformer hardening (`c43d026`) now reports `UNIT_MEASURE`/`UNIT_MULT`, but the schema has no column for the multiplier, so unit and scale would still be lost on storage ([KI-006](14_KNOWN_ISSUES.md#ki-006)) |
| NFR-03 | **Idempotent storage.** Re-ingesting does not duplicate data | `PLANNED`. A unique constraint `(indicator_id, series_key, period)` exists, but `series_key` is positional and verified unstable across requests, so an upsert on it could overwrite the wrong series ([KI-006](14_KNOWN_ISSUES.md#ki-006)). No upsert logic exists |
| NFR-04 | **Traceability.** Each figure traceable to source and run | Gap: observations have no link to `ingestion_runs`, and no raw payload or request metadata is retained ([04](04_DATABASE.md#5-design-gaps), [ADR-0007](adr/0007-observation-identity-and-provenance.md) Proposed) |
| NFR-05 | **Self-documenting API** | `IMPLEMENTED · COMMITTED`: FastAPI OpenAPI at `/docs` |
| NFR-06 | **Testability.** External calls isolated behind services | `IMPLEMENTED · COMMITTED` ([ADR-0003](adr/0003-separate-service-and-api-layers.md)); see [11](11_TESTING.md) |
| NFR-07 | **Security.** Auth, input limits, secret handling | Secrets are in `.env` (git-ignored). No auth ([KI-020](14_KNOWN_ISSUES.md#ki-020)). Input limits are not validated ([KI-003](14_KNOWN_ISSUES.md#ki-003)) |
| NFR-08 | **Performance, availability, scale targets** | `UNKNOWN`: none defined |

## 5. Out of scope (until the owner decides otherwise)
- Real-time or streaming data.
- User accounts and multi-tenancy.
- Any capability not listed above.
