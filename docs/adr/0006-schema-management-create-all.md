# ADR-0006: Schema management via `create_all` (interim)

- **Status:** Accepted as an **interim development mechanism** (implemented in `01440a3`). It is not a migration system. Successor **Proposed**, not accepted: Alembic.
- **Date:** recorded retroactively 2026-12-13
- **Provenance:** Retroactive, from `scripts/create_tables.py`. No owner-written rationale exists.

## Context (inferred, not owner-authored)
The schema is young and changing. Nothing writes observations yet; the local database holds only development data.

## Decision (as observed in code)
Create tables with `Base.metadata.create_all(bind=engine)` via `python -m scripts.create_tables`, after importing all models so they are registered on `Base.metadata`.

## Rationale (unconfirmed)
- No additional tooling is needed during early prototyping.

## What `create_all` is, and is not
Per documented SQLAlchemy behaviour (not exercised against an existing changed table in this repository):

| `create_all` does | `create_all` does not |
|---|---|
| Issue `CREATE TABLE` (and its constraints/indexes) for tables that **do not exist yet** | `ALTER` an existing table: new columns, changed types, nullability, constraints are ignored |
| Skip tables that already exist (`checkfirst`) | Drop or rename anything |
| | Record which schema version a database has |
| | Provide downgrades, data migrations or a reviewable change history |

So it is suitable only while every database can be dropped and recreated. Once a database holds data worth keeping, a model change silently diverges from the real schema ([KI-008](../14_KNOWN_ISSUES.md#ki-008)).

## Alternatives (not recorded as considered by the owner; listed for comparison)
| Option | Pros | Cons |
|---|---|---|
| Alembic | Versioned, reversible, autogenerate from SQLAlchemy models | Setup overhead; a new dependency |
| Hand-written SQL migrations | Explicit | Manual drift management |

## Consequences
- Fixes such as [KI-004](../14_KNOWN_ISSUES.md#ki-004) and [KI-005](../14_KNOWN_ISSUES.md#ki-005), and any schema from [ADR-0007](0007-observation-identity-and-provenance.md), will not reach existing databases through `create_all` ([KI-008](../14_KNOWN_ISSUES.md#ki-008)).

## Proposed successor: Alembic (`PROPOSED`, not accepted, not installed)
Nothing below exists. Alembic is not in `requirements.txt`; adding it requires owner approval ([AGENTS.md](../../AGENTS.md#ask-the-user-first)) and a new ADR when accepted.

Proposed sequence ([08 §3](../08_ROADMAP.md#3-immediate-next-steps-proposed) step 4):
1. Add Alembic, configured to read `DATABASE_URL` and `Base.metadata` (all models imported).
2. Create a **baseline revision** whose upgrade produces exactly the current DDL ([04 §3](../04_DATABASE.md#3-actual-ddl)). Check it by applying it to an empty database and comparing with a `create_all` database.
3. For an existing local database created by `create_all`: confirm it matches the baseline, then `alembic stamp` it to the baseline, rather than re-running the DDL.
4. Make every later schema change (KI-004/005 fixes, ADR-0007 if accepted) a separate, reviewed revision. Retire `scripts/create_tables.py`, or keep it explicitly for throwaway test databases only.
5. Do this **before the first ingestion writes real data**, because that is the point where drop-and-recreate stops being free.

Owner choice inside this proposal: because no real data exists yet, the baseline could instead be taken **after** the ADR-0007 schema change (drop and recreate local databases once). That gives a shorter history but loses a migration that documents the move away from the positional key. Undecided.
