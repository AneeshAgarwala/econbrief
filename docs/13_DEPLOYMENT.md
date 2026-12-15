# 13 — Deployment & Operations

Related: [02 Tech stack](02_TECH_STACK.md) · [03 Architecture](03_ARCHITECTURE.md#6-target-architecture-proposed) · [12 Setup](12_SETUP.md) · [14 Known issues](14_KNOWN_ISSUES.md)

> Status tags are defined in [00_OVERVIEW](00_OVERVIEW.md#status-legend).

## 1. Current state

**EconBrief has no deployment.** The repository has no Dockerfile, compose file, CI workflow, infrastructure-as-code, process manager configuration or hosting configuration. It runs only locally ([12_SETUP](12_SETUP.md)).

| Concern | Current state |
|---|---|
| Hosting / environments | None (`UNKNOWN`, Q6) |
| CI/CD | None. A GitHub remote (`origin`) exists, but there is no `.github/workflows/` |
| Containerisation | None |
| Schema changes | `create_all` only, no migrations ([KI-008](14_KNOWN_ISSUES.md#ki-008)) |
| Secrets | `.env` file (git-ignored) |
| Logging | None configured (uvicorn access logs only) |
| Monitoring / alerting | None. `/health` (liveness) and `/api/v1/database/health` (DB, `IMPLEMENTED · UNCOMMITTED`) exist as building blocks |
| Backups | None defined |
| Scheduled ingestion | None (no ingestion exists yet) |
| Security | No auth, no CORS policy, no rate limiting ([KI-020](14_KNOWN_ISSUES.md#ki-020)) |

## 2. Proposed path to production (`PROPOSED`)

None of this is decided. Record each choice as an ADR.

```mermaid
flowchart LR
    DEV["Developer push"] --> CI["CI<br/>ruff · mypy · pytest<br/>(Postgres service)"]
    CI --> IMG["Build container image"]
    IMG --> REG[("Image registry")]
    REG --> APP["App service<br/>uvicorn/gunicorn workers"]
    APP --> PG[("Managed PostgreSQL")]
    SCH["Scheduler (cron / cloud)"] --> JOB["Ingestion job<br/>same image, CLI entrypoint"]
    JOB --> PG
    JOB --> ABS[("ABS API")]
    APP --> LOGS["Logs + metrics"]
    JOB --> LOGS
```

### Steps, in dependency order
1. **CI first.** Run the test suite on push and PR. This requires [KI-001](14_KNOWN_ISSUES.md#ki-001) to be fixed or a dummy `DATABASE_URL` in CI.
2. **Migrations.** Alembic, run as a release step before the app starts ([ADR-0006](adr/0006-schema-management-create-all.md)).
3. **Container.** A slim Python base image; `uvicorn backend.app.main:app --host 0.0.0.0` (or gunicorn with uvicorn workers); configuration only from the environment.
4. **Hosting.** Any container platform plus managed PostgreSQL. Pick based on cost and familiarity (Q6).
5. **Health checks.** Liveness on `/health`. Readiness on `/api/v1/database/health`, after it returns 503 rather than 500 on failure ([KI-002](14_KNOWN_ISSUES.md#ki-002)).
6. **Ingestion scheduling.** Run the same image with a CLI entrypoint on a schedule ([06 §5](06_DATA_PIPELINE.md#5-planned-ingestion-pipeline)).
7. **Observability.** Structured logs; ingestion run outcomes are already modelled in `ingestion_runs`, so alert on `status=failed`.
8. **Security.** Auth on write endpoints, CORS restricted to the frontend origin, secrets in the platform's secret store, and dependency pinning plus vulnerability scanning ([KI-012](14_KNOWN_ISSUES.md#ki-012)).

## 3. Operational runbook (for the current local setup)

| Task | How |
|---|---|
| Start API | `python -m uvicorn backend.app.main:app --reload` |
| Check liveness | `GET /health` |
| Check DB | `GET /api/v1/database/health` |
| Create schema | `python -m scripts.create_tables` |
| Apply a model change | No migration tool yet. Drop and recreate locally ([KI-008](14_KNOWN_ISSUES.md#ki-008)) |
| Inspect live ABS payload | `python -m scripts.inspect_abs_response` |
