# ADR-0003: Separate service and API layers

- **Status:** Accepted
- **Date:** 2026-12-13. The owner's log `docs/decisions.md` (DEC-003) was first committed in `01440a3`; the layering it describes was already in place in `56a9dde` (ABS client + router).
- **Provenance:** Owner-authored (DEC-003). The *Decision* and *Rationale* below are the owner's words. *Context*, *Implementation check* and *Consequences* were added during documentation and are not owner-authored.

## Context (added retroactively, not owner-authored)
Route handlers that call external APIs directly are hard to test and hard to reuse, for example from an ingestion job.

## Decision (owner)
Keep external API communication separate from FastAPI route handlers.

## Rationale (owner-recorded)
- Separation of concerns.
- Easier unit testing.
- Reusability.
- Easier integration of additional providers.

## Implementation check (verified 2026-12-15 by reading the code)
| Claim | Evidence | Holds? |
|---|---|---|
| Routers make no outbound HTTP calls | `backend/app/api/*.py` import no `httpx`; `api/abs.py` calls `services.abs_client.fetch_abs_data` | Yes |
| Services do not depend on FastAPI | No `fastapi` import anywhere under `backend/app/services/` | Yes |
| Services signal failure with domain exceptions | `abs_client` raises `ABSAPIError` / `ABSAPITimeoutError` (`raise … from exc`). `abs_transformer` (`IMPLEMENTED · COMMITTED`) raises built-in `ValueError`; as committed it can also leak `KeyError`/`IndexError`, which the 2026-12-15 hardening (`c43d026`) turns into `ValueError` ([KI-006](../14_KNOWN_ISSUES.md#ki-006)) | Client yes; transformer partly |
| Routers map domain errors to HTTP | `api/abs.py`: timeout → 504, any other `ABSAPIError` → 502 | Yes, but upstream 4xx is also reported as 502 ([KI-016](../14_KNOWN_ISSUES.md#ki-016)) |
| Unit testing is easier | `tests/unit/test_abs_client.py` tests the client by mocking `httpx`, with no FastAPI involved | Yes |
| Additional providers are easier to add | Only one provider exists. The transformer is ABS-specific (hard-codes `MEASURE`/`REGION`/`FREQ`) and there is no provider interface yet | Not yet tested by a second provider |

## Consequences
- `services/` modules have no FastAPI imports and raise domain exceptions; `api/` maps them to HTTP codes ([03 §3](../03_ARCHITECTURE.md#3-layering-rules)).
- Observed deviation: database access in `api/data_sources.py` (`IMPLEMENTED · COMMITTED`) happens in the router. The decision as written covers *external API* communication, so this is not a violation, but [10_CODING_STANDARDS](../10_CODING_STANDARDS.md#3-proposed-standards) proposes extending the principle to persistence. That extension is `PROPOSED`, not part of this decision.
