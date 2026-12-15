# ADR-0001: Backend framework: FastAPI

- **Status:** Accepted
- **Date:** 2026-12-13 (recorded in `docs/decisions.md`, commit `01440a3`; FastAPI introduced in `736a093`)
- **Provenance:** Owner-authored (DEC-001)

## Context
EconBrief needs an HTTP API in Python to serve economic data and, later, generated briefs.

## Decision
Use FastAPI.

## Rationale (owner-recorded)
- Automatic OpenAPI documentation.
- Pydantic validation.
- Good Python ecosystem.
- Supports asynchronous endpoints.

## Alternatives considered
_Not recorded by the owner._ Common alternatives are listed in [02_TECH_STACK](../02_TECH_STACK.md#fastapi-web-framework-implemented): Flask, Django + DRF, Litestar.

## Consequences
- `/docs` and `/openapi.json` are available at no cost.
- All endpoints are currently sync `def`, so the async capability is not yet used.
