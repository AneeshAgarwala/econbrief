# CLAUDE.md

Guidance for AI coding assistants working in this repository.

## Project

EconBrief is a research tool for Australian economic data, built for economists and researchers. It covers three steps: find ABS and RBA indicators, explore them with their methodology and limitations alongside, and export cited **indicator briefs**. The project is a pilot: built to product quality, and validated by its creator.

**Status:** planning complete, implementation not started. The backend skeleton in `backend/app/` is empty, and `frontend/` is empty.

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
| `docs/Brand.md` | Voice, writing rules, chart conventions |

**Do not treat 🟡 proposed or ⬜ open items as decided.** Ask before acting on them.

## Stack (summary)

- Backend: Python, FastAPI, Pydantic, SQLAlchemy, Alembic, PostgreSQL
- Frontend: Next.js + TypeScript (strict)
- LLM: OpenRouter (client library and model still open)
- Tooling: Ruff, mypy strict, ESLint, Prettier, pytest, Vitest

## Commands

Not set up yet; see Roadmap.md Phase 0. Add the real commands here once they exist: install, run backend, run frontend, test, lint, type-check, ingest, migrate.

## Non-negotiable rules

1. **Never invent data.** No made-up figures, series IDs or source URLs, in code, fixtures or docs. Unverified identifiers are marked as unverified.
2. **Provenance:** every observation carries its series ID, source, retrieval timestamp and release tag.
3. **Revisions never overwrite.** A revision is a new row under a new release.
4. **No silent resampling, interpolation or filling of gaps.**
5. **Values are `NUMERIC`/`Decimal` in storage.** Timestamps are UTC.
6. **LLM output reaches the user only after deterministic validation.** The LLM drafts only the "What the data shows" section and never interpretation.
7. **No causal language** in system-generated text (Brand.md §4).
8. **Backend layers:** `api` → `services` → `models`. Routers never touch the database, and ORM models are never returned from endpoints.
9. **Unit tests make no network calls.** Parsers are tested against saved fixtures in `backend/tests/fixtures/`.
10. **Secrets only in `.env`** (git-ignored). Never in code, fixtures or logs.

## Git

- Conventional Commits, e.g. `feat(ingest): add ABS CPI parser`.
- Feature branches named `<type>/<desc>`, merged into `main` through a PR with CI passing.
- Any change to scope, a decision or the stack updates the matching doc in `docs/` in the same PR.

## Language

Australian English in all user-facing text and docs.
