# CLAUDE.md

Guidance for AI coding assistants working in this repository.

## Project

EconBrief is a research tool for Australian economic data, built for economists and researchers. It covers three steps: find ABS and RBA indicators, explore them with their methodology and limitations alongside, and export cited **indicator briefs**. The project is a pilot: built to product quality, and validated by its creator.

**Status:** Phase 1 (data foundation) complete. Phase 2 (exploration) in progress: theme, search and indicator pages (DISC-1 to DISC-3) and the chart, data table, CSV download, seasonal adjustment switch and transformations (EXPL-1 to EXPL-5), the predefined comparisons (COMP-1 to COMP-3) and the Compare page with Excel export (COMP-5 to COMP-7) are done. The Phase 2 exit check passed locally on 24 December 2026. Phase 3 (guidance) is built (GUID-1, GUID-2, GUID-4, COMP-4, EXPL-6), but its text is a draft until the creator reviews it (GUID-3). Never set a `reviewed_on` date on the creator's behalf. Phase 4 (briefs, BRIEF-1 to BRIEF-8, and AI drafting, AI-1 to AI-5) is built. Phase 5 (pilot validation) is under way: the end-to-end test is built, and the rest is the creator's own use of EconBrief.

## Read first

| Doc | Use it for |
|---|---|
| `docs/PLAN.md` | Product vision, scope and decisions (§13) |
| `docs/Spec.md` | What to build: requirement IDs and acceptance criteria |
| `docs/Roadmap.md` | Phase-by-phase task list. Work from here. |
| `docs/Architecture.md` | Components, data model and flows |
| `docs/Tech_stack.md` | Libraries and services (✅ confirmed / 🟡 proposed / ⬜ open) |
| `docs/Code_standards.md` | Style, testing, git and data-handling rules |
| `docs/Data_catalogue.md` | Indicators and series. **Unverified until marked ✅.** |
| `docs/Brand.md` | Voice, writing rules, chart conventions, visual identity |
| `docs/Economic_schools.md` | Tenets of each economic school: the only guidance for AI interpretation. All nine schools were reviewed on 30 December 2026. **Only the creator sets a school's `Reviewed on` date.** |
| `docs/Pilot_log.md` | The creator's Phase 5 log. Only the creator adds findings, ratings and decisions. |

**Do not treat 🟡 proposed or ⬜ open items as decided.** Ask before acting on them.

## Stack (summary)

- Backend: Python 3.14, FastAPI, Pydantic, SQLAlchemy, SQLite (local only), managed with uv
- No Docker
- Frontend: Next.js 16 + TypeScript (strict), Tailwind v4, pnpm. Read `frontend/AGENTS.md` first: this Next.js version differs from older ones.
- LLM: OpenRouter through the OpenAI SDK, GPT-6.2 Sol by default (`LLM_MODEL` overrides it)
- Tooling: Ruff, mypy strict, ESLint, Prettier, pytest, Vitest, pre-commit. CI requires 80% coverage.

## Commands

Backend (run from `backend/`):

```bash
uv sync                                  # install dependencies
uv run uvicorn app.main:app --reload     # run the API at http://127.0.0.1:8000
uv run pytest                            # tests (fails below 80% coverage)
uv run ruff format . && uv run ruff check .
uv run mypy app tests
uv run alembic upgrade head              # create or upgrade data/econbrief.db
uv run python -m app.ingest              # fetch every pilot series (run manually on release days)
uv run python -m app.ingest --last-run   # show the last ingestion run
uv run python -m app.ingest --catalogue-only  # sync catalogue names and keywords, fetch nothing
uv run python -m app.backup              # copy the database to data/backups/ (do this before ingesting)
uv run python -m app.compare_models --max-usd 1  # compare drafting models (costs money)
uv run python -m app.compare_schools --dry-run  # write the prompts for school readings, call nothing
uv run python -m app.compare_schools --max-usd 1  # draft readings by reviewed schools (costs money)
uv run python -m app.spotcheck           # compare the latest 8 periods of each series with the sources
```

The series catalogue lives in `backend/app/services/catalogue_data.py`. Only add a series after verifying it (docs/Data_catalogue.md §5).

Frontend (run from `frontend/`):

```bash
pnpm install
pnpm dev                                 # http://localhost:3000
pnpm test:coverage                       # tests (fails below 80% coverage)
pnpm lint && pnpm format:check && pnpm typecheck
pnpm build
pnpm test:e2e                            # end-to-end test on synthetic data (first: pnpm exec playwright install chromium)
pnpm gen:api                             # regenerate src/lib/api/schema.ts from the backend's OpenAPI schema
```

Pre-commit hooks (from `backend/`, once): `uv run pre-commit install`. Run all hooks: `uv run pre-commit run --all-files`.

## Non-negotiable rules

1. **Never invent data.** No made-up figures, series IDs or source URLs, in code, fixtures or docs. Unverified identifiers are marked as unverified.
2. **Provenance:** every observation carries its series ID, source, retrieval timestamp and release tag.
3. **Revisions never overwrite.** A revision is a new row under a new release. A period the source withdraws is a new row with a null value.
4. **No silent resampling, interpolation or filling of gaps.**
5. **Values are exact decimals in storage** (decimal text in SQLite). Timestamps are UTC.
6. **LLM output reaches the user only after deterministic validation.** The LLM drafts the "What the data shows" section (facts only) and, separately, labelled "Possible readings" that cite the reviewed tenets in `docs/Economic_schools.md` (Spec.md §5.8). It never writes section 6.
7. **No causal language** in system-generated text (Brand.md §4). A possible reading may describe a mechanism only as a school's view, hedged and with its tenet cited.
8. **Backend layers:** `api` → `services` → `models`. Routers never touch the database, and ORM models are never returned from endpoints.
9. **Unit tests make no network calls.** Parsers are tested against saved fixtures in `backend/tests/fixtures/`.
10. **Secrets only in `.env`** (git-ignored). Never in code, fixtures or logs.

## Git

- Conventional Commits, e.g. `feat(ingest): add ABS CPI parser`.
- Feature branches named `<type>/<desc>`, merged into `main` through a PR with CI passing.
- Any change to scope, a decision or the stack updates the matching doc in `docs/` in the same PR.

## Language

Australian English in all user-facing text and docs.
