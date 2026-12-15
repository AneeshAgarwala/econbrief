# 08 — Development Plan & Roadmap

Related: [00 Overview](00_OVERVIEW.md) · [01 Product vision](01_PRODUCT_VISION.md) · [09 Features](09_FEATURES.md) · [14 Known issues](14_KNOWN_ISSUES.md) · [15 Changelog](15_CHANGELOG.md)

> Status tags are defined in [00_OVERVIEW](00_OVERVIEW.md#status-legend). Phases 0–1 reflect what exists. **Phases 2+ are `PROPOSED`**: the order follows dependencies, and the owner has not approved it. **No dates are known** (Q10).

## 1. Where the project is

```mermaid
gitGraph
    commit id: "c3c0ed4 Initial commit"
    commit id: "8c5df5a project structure"
    commit id: "736a093 FastAPI backend"
    branch feature/abs-api-integration
    commit id: "56a9dde ABS API"
    commit id: "01440a3 DB + models"
    commit id: "67bd680 sources API (local)"
    commit id: "df201b0 transformer (local)"
    commit id: "0298797 docs (local)"
    commit id: "423c25b endpoint tests (local)"
    commit id: "c43d026 transformer hardening (local)"
    commit id: "b811a7a env placeholder (local)"
    commit id: "docs refresh (local)" type: HIGHLIGHT
```

- `main` holds only the initial FastAPI backend (`/`, `/health`).
- `feature/abs-api-integration` is pushed to `origin` at `01440a3`. The later commits (`67bd680`, `df201b0`, `0298797`, `423c25b`, `c43d026`, `b811a7a` and the documentation refresh) exist locally and are **not pushed** (as of 2026-12-15).

## 2. Phases

| Phase | Goal | Status | Exit criteria |
|---|---|---|---|
| 0 | Project skeleton, FastAPI, health | `IMPLEMENTED · COMMITTED` (on `main`) | — |
| 1 | ABS fetch + schema + source registry + transformer | **In progress**: all `IMPLEMENTED` and `COMMITTED` locally (not pushed, not merged) | All Phase-1 work committed and merged to `main`; tests pass without a manual `.env` hack |
| 2 | Hardening of the foundation | `PROPOSED` | KI-001, KI-002, KI-003, KI-004, KI-008 resolved; Alembic baseline; CI running tests |
| 3 | Ingestion pipeline ([F-006](09_FEATURES.md#f-006-ingestion-pipeline-planned)) | `PLANNED` | Prerequisites in [06 §5](06_DATA_PIPELINE.md#5-planned-ingestion-pipeline) resolved (KI-005, KI-006, KI-007, KI-009); one ABS dataflow ingested idempotently, with run tracking; re-running does not duplicate rows |
| 4 | Query API ([F-007](09_FEATURES.md#f-007-indicator--observation-query-api-planned)) | `PLANNED` | Indicators and observations retrievable with filters; route-level tests |
| 5 | Frontend | `PLANNED` (stack `UNKNOWN`) | Owner decides scope and stack (Q4) |
| 6 | AI briefs ([F-008](09_FEATURES.md#f-008-ai-research-briefs-planned), [07](07_AI_RAG.md)) | `PLANNED`; design `PROPOSED` | Q2/Q5 answered; facts-then-narrate MVP with numeric-faithfulness check |
| 7 | Deployment & operations ([13](13_DEPLOYMENT.md)) | `PROPOSED` | Containerised; hosted environment; scheduled ingestion; logs/monitoring |

```mermaid
flowchart LR
    P1["Phase 1<br/>finish + commit"] --> P2["Phase 2<br/>hardening"]
    P2 --> P3["Phase 3<br/>ingestion"]
    P3 --> P4["Phase 4<br/>query API"]
    P4 --> P5["Phase 5<br/>frontend"]
    P4 --> P6["Phase 6<br/>AI briefs"]
    P2 --> P7["Phase 7<br/>deploy/ops"]
    P3 --> P7
```

## 3. Immediate next steps (`PROPOSED`)

1. Push `feature/abs-api-integration` and open a PR to `main`.
2. Fix [KI-001](14_KNOWN_ISSUES.md#ki-001) in the application. The test suite no longer needs `.env` (`tests/conftest.py`, `423c25b`), but importing the app still requires `DATABASE_URL`. For example, lazy engine creation or a settings object.
3. Owner decides observation identity and provenance ([ADR-0007](adr/0007-observation-identity-and-provenance.md), Proposed) and null handling ([KI-005](14_KNOWN_ISSUES.md#ki-005)). Defensive transformer changes are done (`c43d026`); identity-related transformer work waits for that decision ([KI-006](14_KNOWN_ISSUES.md#ki-006)).
4. Introduce Alembic ([ADR-0006](adr/0006-schema-management-create-all.md)).
5. Add CI that runs `pytest` ([13](13_DEPLOYMENT.md)).
6. Write the README (currently empty, [KI-017](14_KNOWN_ISSUES.md#ki-017)).

## 4. Working agreement (observed)
- Feature branches off `main` (`feature/<topic>`).
- Conventional-commit prefixes (`feat:`, `chore:`).
- See [10_CODING_STANDARDS](10_CODING_STANDARDS.md#git-workflow).
