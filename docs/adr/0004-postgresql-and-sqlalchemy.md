# ADR-0004: PostgreSQL + SQLAlchemy 2.x ORM

- **Status:** Accepted in code (engine and models committed in `01440a3`). **Rationale unconfirmed: owner review needed.**
- **Date:** recorded retroactively 2026-12-13
- **Provenance:** Retroactive. The decision is visible in code (`backend/app/db/database.py`, `backend/app/models/`, `.env.example` uses the `postgresql+psycopg` driver URL, `requirements.txt` lists `sqlalchemy` and `psycopg[binary]`). The owner wrote no rationale; everything under *Context*, *Possible rationale* and *Alternatives* is inferred during documentation and must not be read as the owner's reasoning.

## Context (inferred, not owner-authored)
Economic observations must be stored durably, queried by indicator, geography and period, and not duplicated when the same data is ingested again.

## Decision (as observed in code)
Use PostgreSQL as the database, accessed through the SQLAlchemy 2.x ORM (typed `Mapped[...]` declarative models) with the psycopg 3 driver.

## Possible rationale (inferred retroactively; replace with the owner's)
These are reasons commonly given for this stack. None was stated by the owner.
- Exact `NUMERIC` type for statistics (used: `observations.value` is `NUMERIC(20,6)`).
- Mature, widely hosted, free.
- SQLAlchemy is the standard Python ORM; its 2.0 typed API integrates with type checkers.

## What exists today vs. what PostgreSQL would make possible
Kept separate so that a capability of the database is not mistaken for a feature of EconBrief.

| Topic | PostgreSQL capability | EconBrief today |
|---|---|---|
| Unique constraints | Enforced by the database | `IMPLEMENTED · COMMITTED`: `data_sources.name` unique; `observations` unique on `(indicator_id, series_key, period)`. A violation raises `IntegrityError`; the sources API maps it to 409 (`IMPLEMENTED · UNCOMMITTED`). |
| Idempotent upsert (`INSERT … ON CONFLICT DO UPDATE`, exposed in SQLAlchemy via the PostgreSQL dialect's `insert().on_conflict_do_update`) | Available | `PLANNED`. **No code performs an upsert.** Nothing writes observations at all ([KI-007](../14_KNOWN_ISSUES.md#ki-007)). A unique constraint is a precondition for an upsert, not an upsert. The current observation key is also unsafe to upsert on ([KI-006](../14_KNOWN_ISSUES.md#ki-006), [ADR-0007](0007-observation-identity-and-provenance.md)). |
| Exact decimals | `NUMERIC(p,s)` | `IMPLEMENTED · COMMITTED` as `NUMERIC(20,6)`. Verified locally (read-only `SELECT`, 2026-12-15): values are **silently rounded** to 6 decimal places, and values ≥ 10¹⁴ fail with `NumericValueOutOfRange`. See [ADR-0005 review](0005-observation-storage-model.md#technical-review-2026-12-15). |
| Vector search (`pgvector` extension) | Possible as an extension | `PROPOSED` / not evaluated. No extension is installed by the code, no embedding exists, and its availability on the local server was not checked. It is an option for [07 AI/RAG](../07_AI_RAG.md), not a reason recorded for this decision. |

## Alternatives (not recorded as considered by the owner; listed for comparison)
| Option | Pros | Cons |
|---|---|---|
| SQLite | Zero ops | Weaker concurrency; harder hosted deployment |
| DuckDB | Fast analytics | Not designed as a multi-client OLTP server |
| SQLModel | Shares Pydantic models | Thinner abstraction over SQLAlchemy; smaller community |
| Raw SQL (psycopg) | Full control | More boilerplate; no model metadata for `create_all` |

## Consequences
- Requires a running Postgres for DB endpoints. Separately, `database.py` raises at import when `DATABASE_URL` is unset, so even tests that never touch the database need it ([KI-001](../14_KNOWN_ISSUES.md#ki-001)). That is a consequence of how the module is written, not of choosing PostgreSQL.
- SQLAlchemy infers nullability from annotations ([KI-004](../14_KNOWN_ISSUES.md#ki-004)).
- Schema changes need a migration tool once data exists ([ADR-0006](0006-schema-management-create-all.md)).
