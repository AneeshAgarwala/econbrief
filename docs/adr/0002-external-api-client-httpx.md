# ADR-0002: External API client: HTTPX

- **Status:** Accepted
- **Date:** 2026-12-13 (recorded in `docs/decisions.md`; HTTPX used since `56a9dde`)
- **Provenance:** Owner-authored (DEC-002)

## Context
The ABS Data API (and future providers) must be called with bounded latency and clear failure handling.

## Decision
Use HTTPX.

## Rationale (owner-recorded)
- HTTP communication.
- Timeout configuration.
- Exception handling.
- Supports synchronous and asynchronous requests.

## Alternatives considered
_Not recorded by the owner._ See [02_TECH_STACK](../02_TECH_STACK.md#httpx-outbound-http-implemented): `requests`, `aiohttp`, `urllib3`.

## Consequences
- `abs_client.py` uses `httpx.get(..., timeout=20.0)` and maps `TimeoutException`, `HTTPStatusError` and `RequestError` to domain errors.
- Tests mock `httpx.get` with `monkeypatch`.
- Switching to `httpx.AsyncClient` later requires no new dependency.
