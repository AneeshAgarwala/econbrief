# EconBrief

**From economic data to research insight.**

EconBrief is a research tool for Australian economic data from the ABS and RBA. You can find indicators, explore them with their methodology and limitations alongside, and export cited indicator briefs.

> Status: pilot in development. Phases 1 (data) and 2 (exploration and comparison) are complete, with 46 ABS and RBA series. Phase 3 (guidance) is built and awaits review. Phase 4 (briefs) works, including AI drafting of facts, which needs an OpenRouter key in `.env`. See [docs/Roadmap.md](docs/Roadmap.md).

## Documentation

| Document | Contents |
|---|---|
| [PLAN.md](docs/PLAN.md) | Product plan and decisions |
| [Spec.md](docs/Spec.md) | Pilot requirements |
| [Roadmap.md](docs/Roadmap.md) | Phases and tasks |
| [Architecture.md](docs/Architecture.md) | System design and data model |
| [Tech_stack.md](docs/Tech_stack.md) | Technology choices |
| [Code_standards.md](docs/Code_standards.md) | Coding, testing and git conventions |
| [Data_catalogue.md](docs/Data_catalogue.md) | Indicators and data sources |
| [Brand.md](docs/Brand.md) | Voice, writing and chart conventions |
| [Economic_schools.md](docs/Economic_schools.md) | Tenets that guide AI interpretation (reviewed 30 December 2026) |
| [Pilot_log.md](docs/Pilot_log.md) | Log of the pilot: research sessions, errors found and results |

## Prerequisites

- Python 3.14 and [uv](https://docs.astral.sh/uv/)
- Node.js 24+ and [pnpm](https://pnpm.io/)

## Setup

```bash
cp .env.example .env          # then fill in values

# Backend
cd backend
uv sync
uv run pre-commit install     # git hooks for the whole repository
uv run uvicorn app.main:app --reload   # http://127.0.0.1:8000/health

# Frontend (in a second terminal)
cd frontend
pnpm install
pnpm dev                      # http://localhost:3000 (calls the API at http://127.0.0.1:8000; set NEXT_PUBLIC_API_URL in frontend/.env.local to change it)
pnpm gen:api                  # regenerate API types after changing a backend schema
```

The database is a local SQLite file at `data/econbrief.db` (git-ignored). To create it and load the data:

```bash
cd backend
uv run alembic upgrade head
uv run python -m app.ingest       # about a minute; rerun on release days
uv run python -m app.spotcheck    # confirm the latest 8 periods of each series match ABS and RBA
```

After pulling a change, run `uv run alembic upgrade head` and `uv run python -m app.ingest --catalogue-only` to update the database without fetching data.

Your briefs and the revision history cannot be downloaded again, so back the database up before each ingestion, and keep a copy on another disk:

```bash
uv run python -m app.backup                 # to data/backups/
uv run python -m app.backup --to D:/backups # or any folder
```

## Checks

```bash
# Backend (from backend/)
uv run ruff format --check . && uv run ruff check . && uv run mypy app tests && uv run pytest

# Frontend (from frontend/)
pnpm exec next typegen && pnpm format:check && pnpm lint && pnpm typecheck && pnpm test:coverage && pnpm build

# End-to-end test of the main user journey (from frontend/)
pnpm exec playwright install chromium   # once, and after Playwright is updated
pnpm test:e2e
```

The end-to-end test uses its own ports and a temporary database of synthetic values, never yours. It makes a production build that points at that test API, so run `pnpm build` again before `pnpm start`.

Both test suites fail below 80% coverage. CI runs the same checks on every pull request.

## Licence

See [LICENSE](LICENSE).
