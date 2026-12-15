# EconBrief — Documentation Overview

EconBrief is a Python/FastAPI backend that describes itself as an *"Economic Research Intelligence Platform"* (`backend/app/main.py`). Today it can proxy statistical data from the Australian Bureau of Statistics (ABS) Data API, flatten ABS SDMX-JSON responses into records, and manage a small PostgreSQL schema for data sources, indicators, observations and ingestion runs. A persisted ingestion pipeline, a frontend and AI-generated research briefs are **not** implemented yet.

> **Baseline for every document in this folder:** branch `feature/abs-api-integration`, inspected on **2026-12-13** and re-audited on **2026-12-15**. As of 2026-12-15 every change is committed, but the commits after `01440a3` are local and **not pushed** (`origin` is still at `01440a3`): `67bd680` (data-sources API, DB health, `get_db`), `df201b0` (SDMX-JSON transformer), `0298797` (documentation), `423c25b` (endpoint tests), `c43d026` (transformer hardening), `b811a7a` (`.env.example` placeholder), and the documentation refresh that contains this note.
>
> **Licence:** MIT (`LICENSE`).

---

## Status legend

Status has **two independent axes**. Keep them separate: code can be implemented locally and still be uncommitted, and that is not a contradiction. Tags are plain text so that people and coding agents can grep for them.

**Implementation status: does it exist and work as code?**

| Tag | Meaning |
|---|---|
| `IMPLEMENTED` | The code exists in the working tree and does what the docs say (by reading the code, and by running it where stated). This says nothing about git. |
| `PLANNED` | Not built. Intent is evidenced by the repo (stub, unused model, recorded decision) or by the owner's briefs. |
| `PROPOSED` | Not built. A design suggested in these docs. It has **not** been accepted by the owner. |
| `UNKNOWN` | Cannot be established from the repository. Owner input is required. |

**Repository status: where is it in git?** This only applies to things that exist: `IMPLEMENTED` code and files.

| Tag | Meaning |
|---|---|
| `COMMITTED` | In a commit on `feature/abs-api-integration` (`01440a3` or earlier). Only `/` and `/health` (`736a093`) are on `main`. |
| `UNCOMMITTED` | Tracked by git (staged, or a committed file with local modifications) but not in any commit. It can be lost and hasn't been reviewed. |
| `UNTRACKED` | Exists locally, but git doesn't know about it. It is absent from clones (e.g. the empty `frontend/` folder). |

**Notation:** write both, e.g. `IMPLEMENTED · UNCOMMITTED`. A bare `IMPLEMENTED` in older prose means `IMPLEMENTED · COMMITTED`. A file on its own can carry just its repository status (e.g. "`pytest.ini` (`UNCOMMITTED`)"). "Partially implemented" is expressed in words next to the tag, not as a separate tag.

---

## Documentation index

| # | Document | What it answers |
|---|---|---|
| 00 | **Overview** (this file) | Index, status snapshot, open questions |
| 01 | [Product vision & requirements](01_PRODUCT_VISION.md) | Why EconBrief exists; FR/NFR with status |
| 02 | [Technical stack](02_TECH_STACK.md) | Each technology, observed version, rationale, alternatives |
| 03 | [System architecture](03_ARCHITECTURE.md) | Layers, components, request flows |
| 04 | [Database design](04_DATABASE.md) | ERD, actual DDL, constraints, gaps |
| 05 | [API design](05_API.md) | Every endpoint and its verified behaviour |
| 06 | [Data sources & ingestion pipeline](06_DATA_PIPELINE.md) | ABS/SDMX, client, transformer, planned pipeline |
| 07 | [AI/RAG architecture](07_AI_RAG.md) | **Planned/proposed only.** Nothing here is built |
| 08 | [Development plan & roadmap](08_ROADMAP.md) | Phases, exit criteria, sequencing |
| 09 | [Feature specifications](09_FEATURES.md) | Per-feature specs (F-001…) |
| 10 | [Coding standards](10_CODING_STANDARDS.md) | Observed conventions + proposed rules |
| 11 | [Testing strategy](11_TESTING.md) | Current tests, last verified run, gaps, strategy |
| 12 | [Environment setup](12_SETUP.md) | Local setup, verified commands |
| 13 | [Deployment & operations](13_DEPLOYMENT.md) | Current state (local only), proposed ops |
| 14 | [Known issues](14_KNOWN_ISSUES.md) | Bugs and limitations (KI-001…) |
| 15 | [Changelog](15_CHANGELOG.md) | History by commit and working tree |
| — | [Architecture decision records](adr/README.md) | ADR-0001… |
| — | [`AGENTS.md`](../AGENTS.md) | Operating rules for coding agents |

`docs/decisions.md` (the owner's original decision log) was removed in the documentation commit. Its entries DEC-001…003 live on, with the owner's wording, as ADR-0001…0003 in [`adr/`](adr/README.md); the original file remains in git history at `01440a3`.

---

## Status snapshot (2026-12-13)

```mermaid
flowchart LR
    subgraph Implemented["IMPLEMENTED (committed unless marked)"]
        H["/ and /health"]
        ABS["ABS proxy endpoint<br/>/api/v1/abs/data/..."]
        CL["ABS client<br/>(httpx, error mapping)"]
        TR["SDMX-JSON transformer<br/>(not wired)"]
        M["ORM models: 4 tables"]
        DS["Data-sources API (create/list)"]
        DBH["DB health endpoint"]
    end
    subgraph Planned["PLANNED / PROPOSED"]
        ING["Ingestion pipeline<br/>fetch → transform → persist"]
        API2["Indicator / observation read APIs"]
        FE["Frontend (stack UNKNOWN)"]
        RAG["AI/RAG briefs"]
        OPS["CI, deployment, migrations"]
    end
    CL --> TR -.-> ING
    M -.-> ING
    ING -.-> API2 -.-> FE
    ING -.-> RAG
```

| Capability | Implementation | Repository | Details |
|---|---|---|---|
| Root and `/health` liveness endpoints | `IMPLEMENTED` | `COMMITTED` (also on `main`) | [05_API](05_API.md) |
| ABS data proxy endpoint (raw passthrough, **stores nothing**) | `IMPLEMENTED` | `COMMITTED` | [05_API](05_API.md), [03 §1.1](03_ARCHITECTURE.md#11-two-data-paths-the-abs-proxy-today-ingestion-later) |
| ABS HTTP client with typed errors | `IMPLEMENTED` | `COMMITTED` | [06_DATA_PIPELINE](06_DATA_PIPELINE.md) |
| SQLAlchemy models + `create_all` script | `IMPLEMENTED` | `COMMITTED` | [04_DATABASE](04_DATABASE.md) |
| `get_db` session dependency | `IMPLEMENTED` | `COMMITTED` (`67bd680`) | [03_ARCHITECTURE](03_ARCHITECTURE.md) |
| DB health endpoint | `IMPLEMENTED` | `COMMITTED` (`67bd680`) | [05_API](05_API.md) |
| Data-sources create/list API | `IMPLEMENTED` | `COMMITTED` (`67bd680`) | [05_API](05_API.md) |
| SDMX-JSON → flat records transformer | `IMPLEMENTED`, not wired into anything | `COMMITTED` (`df201b0`); defensive hardening in `c43d026` | [06_DATA_PIPELINE](06_DATA_PIPELINE.md) |
| Tests for data-sources API, DB health and transformer (real ABS fixtures, in-memory SQLite) | `IMPLEMENTED` | `COMMITTED` (`423c25b`, `c43d026`) | [11_TESTING](11_TESTING.md) |
| Persisting observations / ingestion runs | `PLANNED` (tables exist; nothing writes to them) | — | [06_DATA_PIPELINE](06_DATA_PIPELINE.md), [ADR-0007](adr/0007-observation-identity-and-provenance.md) (Proposed) |
| Frontend | `PLANNED` (stack `UNKNOWN`) | empty `frontend/` folder is `UNTRACKED` | [08_ROADMAP](08_ROADMAP.md) |
| AI/RAG research briefs | `PLANNED` (owner brief), design `PROPOSED` | — | [07_AI_RAG](07_AI_RAG.md) |
| Migrations, CI, deployment, auth | Not present | — | [13_DEPLOYMENT](13_DEPLOYMENT.md), [14_KNOWN_ISSUES](14_KNOWN_ISSUES.md) |

**Test status (verified 2026-12-15):** 32 tests collected, 32 passed, 1 deprecation warning. The suite no longer needs `.env` or PostgreSQL (`tests/conftest.py`, `423c25b`); the app itself still does ([KI-001](14_KNOWN_ISSUES.md#ki-001)). Details: [11_TESTING](11_TESTING.md).

---

## Open questions (`UNKNOWN`: owner input needed)

These cannot be established from the repository. Each linked document marks them where they matter.

| # | Question | Affects |
|---|---|---|
| Q1 | Who are the target users (analysts, policy teams, journalists)? What problem does a "brief" solve for them? | [01](01_PRODUCT_VISION.md), [07](07_AI_RAG.md) |
| Q2 | What is a "brief"? (Format, length, cadence, citations required?) | [01](01_PRODUCT_VISION.md), [07](07_AI_RAG.md), [09](09_FEATURES.md) |
| Q3 | Which data sources beyond ABS (e.g. central bank, treasury, international), and which ABS dataflows first? | [06](06_DATA_PIPELINE.md) |
| Q4 | Frontend technology and scope? (`frontend/` is an empty, untracked local folder.) | [02](02_TECH_STACK.md), [08](08_ROADMAP.md) |
| Q5 | LLM provider, embedding model, vector store, cost ceiling? | [07](07_AI_RAG.md) |
| Q6 | Deployment target, environments, CI provider? | [13](13_DEPLOYMENT.md) |
| Q7 | Authentication/authorisation model? (All endpoints are currently open.) | [05](05_API.md), [14](14_KNOWN_ISSUES.md) |
| Q8 | Minimum supported Python and PostgreSQL versions? (Only local versions are known: Python 3.14.10, PostgreSQL 18.7.) | [02](02_TECH_STACK.md), [12](12_SETUP.md) |
| Q9 | Why PostgreSQL and SQLAlchemy were chosen (no rationale is recorded)? | [adr/0004](adr/0004-postgresql-and-sqlalchemy.md) |
| Q10 | Roadmap dates and milestones? | [08](08_ROADMAP.md) |

---

## Keeping these docs accurate

- **Single source of truth per topic.** Endpoint details live only in [05_API](05_API.md), the schema only in [04_DATABASE](04_DATABASE.md), and issues only in [14_KNOWN_ISSUES](14_KNOWN_ISSUES.md). Other docs link to them rather than repeating them.
- When code changes, update the owning doc, [15_CHANGELOG](15_CHANGELOG.md), and (if a bug is fixed or found) [14_KNOWN_ISSUES](14_KNOWN_ISSUES.md). Record significant decisions as a new ADR.
- Move items from `PLANNED`/`PROPOSED` to `IMPLEMENTED` only when the code is committed **and** tested.
- The full update checklist for agents is in [`AGENTS.md`](../AGENTS.md#5-documentation-obligations).
