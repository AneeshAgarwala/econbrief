# 12 — Environment Setup

Related: [02 Tech stack](02_TECH_STACK.md) · [04 Database](04_DATABASE.md) · [11 Testing](11_TESTING.md) · [13 Deployment](13_DEPLOYMENT.md)

> **Verified** (Windows 10, Git Bash, 2026-12-13/15): running tests, starting uvicorn, the module form of the scripts being importable, and running a script by path failing. Everything else here (venv creation, `pip install`, `createdb`, PowerShell activation, the `curl` example) is standard usage that was **not** executed in this environment.

## 1. Prerequisites
| Tool | Version | Notes |
|---|---|---|
| Python | ≥ 3.10 required by the code; 3.14.10 used locally | Declared minimum `UNKNOWN` (Q8) |
| PostgreSQL | 18.7 used locally | Minimum `UNKNOWN` |
| Git | any recent | |

## 2. First-time setup

```bash
git clone <repo-url> econbrief && cd econbrief

# 1. Virtual environment
python -m venv .venv
# PowerShell:  .\.venv\Scripts\Activate.ps1
# Git Bash:    source .venv/Scripts/activate
# macOS/Linux: source .venv/bin/activate

# 2. Dependencies (unpinned; see KI-012)
pip install -r requirements.txt

# 3. Configuration
cp .env.example .env        # PowerShell: Copy-Item .env.example .env
# edit .env and set DATABASE_URL, e.g.
# DATABASE_URL=postgresql+psycopg://postgres:<password>@localhost:5432/econbrief
```

### 2.1 Database
```bash
# create the database (any method), e.g.
createdb -U postgres econbrief        # or: psql -U postgres -c "CREATE DATABASE econbrief;"

# create tables from the ORM models (run from the repo root, as a module)
python -m scripts.create_tables
```
- Scripts **must** run as modules from the repo root. `python scripts/<name>.py` fails with `ModuleNotFoundError: No module named 'backend'` (verified, [KI-011](14_KNOWN_ISSUES.md#ki-011)).
- `create_all` only creates tables that are missing. It does **not** alter existing tables ([KI-008](14_KNOWN_ISSUES.md#ki-008)). After changing a model locally, drop and recreate the affected tables, or wait for migrations.

## 3. Run the API

```bash
python -m uvicorn backend.app.main:app --reload
```
Verified: the server starts, `GET /health` → `{"status":"healthy"}`, and `GET /docs` → 200. Then open <http://127.0.0.1:8000/docs>.

- Requires `DATABASE_URL` to be set even for non-DB endpoints ([KI-001](14_KNOWN_ISSUES.md#ki-001)).
- `GET /api/v1/database/health` confirms DB connectivity.
- Optionally register ABS as a source:
  ```bash
  curl -X POST http://127.0.0.1:8000/api/v1/sources/ \
       -H "Content-Type: application/json" \
       -d '{"name":"Australian Bureau of Statistics","base_url":"https://data.api.abs.gov.au/rest"}'
  ```

## 4. Run tests
```bash
python -m pytest
```
For the expected result, see the last verified run in [11 §2](11_TESTING.md#2-last-verified-run).

## 5. Utility scripts

| Command | Purpose | Notes |
|---|---|---|
| `python -m scripts.create_tables` | `Base.metadata.create_all` | Verified importable. Prints "Database tables created successfully!" |
| `python -m scripts.inspect_abs_response` | Calls the **live** ABS API (`RES_DWELL`) and prints the SDMX structure | `COMMITTED` (`df201b0`). Needs network. The script itself was not run; the same request made through `fetch_abs_data` succeeded on 2026-12-15 |
| `scripts/check_database.py` | **Does not check anything.** It duplicates `db/database.py` (engine/session/Base definitions) and runs no query | [KI-010](14_KNOWN_ISSUES.md#ki-010). Use `GET /api/v1/database/health` instead |

## 6. Environment variables

| Variable | Required | Used by | Example |
|---|---|---|---|
| `DATABASE_URL` | **Yes**, at import time | `backend/app/db/database.py` | `postgresql+psycopg://postgres:<password>@localhost:5432/econbrief` |

That is the only variable read anywhere in the code. The ABS base URL and timeout are hard-coded.

## 7. Troubleshooting

| Symptom | Cause / fix |
|---|---|
| `RuntimeError: DATABASE_URL is not configured.` on start or in pytest | `.env` is missing or the variable is empty. Copy `.env.example` |
| `ModuleNotFoundError: No module named 'backend'` | Run from the repo root and use `python -m scripts.<name>` |
| 500 from `/api/v1/database/health` or `/api/v1/sources/` | Postgres is not reachable or the credentials are wrong ([KI-002](14_KNOWN_ISSUES.md#ki-002)) |
| 307 on `/api/v1/sources` | Use the trailing slash `/api/v1/sources/` ([KI-015](14_KNOWN_ISSUES.md#ki-015)) |
| A new column does not appear after editing a model | `create_all` doesn't migrate ([KI-008](14_KNOWN_ISSUES.md#ki-008)) |
