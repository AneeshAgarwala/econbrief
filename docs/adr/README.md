# Architecture Decision Records

Related: [00 Overview](../00_OVERVIEW.md) · [02 Tech stack](../02_TECH_STACK.md) · [AGENTS.md](../../AGENTS.md)

An ADR records one significant decision: its context, the decision itself, alternatives and consequences. ADRs are immutable once accepted. To change a decision, write a new ADR that supersedes the old one. Clarifications that leave the decision unchanged (provenance labels, implementation checks, dated technical reviews) may be added to an accepted ADR; they must never rewrite the owner's words.

**Provenance matters.** ADR-0001…0003 were migrated from the owner's original `docs/decisions.md` (DEC-001…003), with the owner's rationale text preserved. That file was removed after migration; it remains in git history at `01440a3`. ADR-0007 is a **proposal** drafted during a documentation review; it is not a decision. ADR-0004…0006 were **recorded retroactively** from decisions visible in the code, *without* a rationale written by the owner. Their "Rationale" sections are marked unconfirmed and need owner review.

| ADR | Title | Status | Provenance |
|---|---|---|---|
| [0001](0001-backend-framework-fastapi.md) | Backend framework: FastAPI | Accepted | Owner (DEC-001) |
| [0002](0002-external-api-client-httpx.md) | External API client: HTTPX | Accepted | Owner (DEC-002) |
| [0003](0003-separate-service-and-api-layers.md) | Separate service and API layers | Accepted | Owner (DEC-003) |
| [0004](0004-postgresql-and-sqlalchemy.md) | PostgreSQL + SQLAlchemy 2.x ORM | Accepted (in code); rationale unconfirmed | Retroactive |
| [0005](0005-observation-storage-model.md) | Observation storage model | Accepted (in code); rationale unconfirmed; [technical review](0005-observation-storage-model.md#technical-review-2026-12-15) finds its identity unsafe for ingestion | Retroactive |
| [0006](0006-schema-management-create-all.md) | Schema management via `create_all` (interim) | Accepted (interim); Alembic proposed | Retroactive |
| [0007](0007-observation-identity-and-provenance.md) | Observation identity, provenance and ingestion-run linkage | **Proposed**: awaiting owner decision | Drafted in documentation review |

## Writing a new ADR
1. Copy [0000-template.md](0000-template.md) to `NNNN-short-title.md` (next number).
2. Status starts as `Proposed`. Change it to `Accepted` only when the owner agrees.
3. Add it to the table above, and link it from the docs it affects.
4. Decisions expected soon: migrations tool, LLM provider, vector store, frontend stack, hosting ([00 open questions](../00_OVERVIEW.md#open-questions-unknown-owner-input-needed)).
