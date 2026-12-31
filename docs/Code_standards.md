# EconBrief — Code Standards

**Version:** 0.1 (pilot) · **Last updated:** 17 December 2026
**Related:** [Tech_stack.md](Tech_stack.md) · [Spec.md](Spec.md)

These standards apply to all code in this repository. Items marked ⬜ are still open.

---

## 1. Principles

1. **Correctness of data comes first.** A wrong figure is the most serious defect EconBrief can have. Any code that touches observations is tested and reviewed more carefully than anything else.
2. **Provenance travels with the data.** A value never moves through the system without its series ID, source and retrieval timestamp.
3. **Explicit over clever.** Readable code is better than compact code, and typed interfaces are better than implicit ones.
4. **Small, reviewable changes.** One concern per pull request.

---

## 2. Repository layout

```
backend/
  app/
    api/        # FastAPI routers: HTTP concerns only
    schemas/    # Pydantic request and response models
    models/     # SQLAlchemy ORM models
    services/   # Business logic: ingestion, transformations, comparison, briefs, LLM
    main.py     # App factory
  tests/        # Mirrors app/ structure
frontend/       # Next.js app (see section 4)
docs/           # Plan, spec and standards
```

**Layer rules (backend):**

- `api` → `services` → `models`. Routers never query the database directly, and services never import from `api`.
- `schemas` define the API contract. ORM models are never returned from endpoints.
- External I/O (HTTP fetches, LLM calls) is contained in dedicated service modules, so tests can replace it.

---

## 3. Python

### 3.1 Tooling ✅

- **Ruff** handles linting and formatting. Configuration lives in `pyproject.toml`. Line length is 100.
  - Rule sets: `E`, `F`, `I` (imports), `B` (bugbear), `UP` (pyupgrade), `N` (naming), `S` (security), `SIM`, `RUF`.
- **mypy** runs with `strict = true`. Any `# type: ignore` needs a specific error code and a comment explaining why.

### 3.2 Style

- Full type hints on every function, method and module-level constant.
- Naming: `snake_case` for functions and variables, `PascalCase` for classes, `UPPER_SNAKE_CASE` for constants.
- Docstrings (Google style) on public functions and classes in `services/`. Explain *why*, not *what*.
- No bare `except:`. Catch specific exceptions, and re-raise with context (`raise X from e`).
- Use `logging`, never `print`. Logs are structured (key–value), and secrets never appear in them.
- Configuration comes only through pydantic-settings, never from `os.environ` scattered through the code.

### 3.3 Data handling rules

These rules are specific to EconBrief and are checked in review.

| Rule | Reason |
|---|---|
| Store observation values as exact decimals (`Decimal` in Python; decimal text in SQLite via a SQLAlchemy `TypeDecorator`), and convert to float only for charting. | Avoids rounding drift between the stored value and the published one. |
| Represent periods with an explicit type (e.g. period start date + frequency), never a free-text string. | Monthly, quarterly and daily series must line up correctly. |
| Store all timestamps in UTC. Convert to Australia/Sydney only for display. | ABS and RBA release times are in Australian local time. |
| Never overwrite an observation in place. A revision creates a new record with a release tag. | Revisions must stay traceable. |
| Never resample, interpolate or fill missing data unless the user explicitly asks for it, and label it when they do. | Analytical transparency (PLAN.md §8). |
| Each series carries `unit`, `frequency` and `seasonal_adjustment` as required, typed fields. | Needed for comparison compatibility checks. |

### 3.4 LLM code rules

- Prompts live in versioned files (`services/llm/prompts/`), not inline strings. Every draft records the prompt version.
- Model ID and settings come from configuration. Reasoning effort is fixed. Temperature is not set, as several current models do not accept it.
- LLM output is **never** shown to the user before the deterministic validator has passed it.
- The LLM receives only the data and metadata it needs, and never secrets.
- Interpretation follows `docs/Economic_schools.md` only. Code reads the tenets from that file, never from a copy, and rejects a tenet ID that is not in the chosen school's section.

---

## 4. TypeScript / Next.js

### 4.1 Tooling ✅

- TypeScript `strict: true`, plus `noUncheckedIndexedAccess`.
- ESLint with `next/core-web-vitals`, `@typescript-eslint/recommended-type-checked` and `eslint-config-prettier`.
- Prettier for formatting. Configuration is committed, and nothing is formatted by hand.

### 4.2 Style

- No `any`. Use `unknown` and narrow the type instead.
- API types are **generated** from the backend's OpenAPI schema and never hand-written.
- Components: `PascalCase.tsx`, one exported component per file, function components only.
- Server Components are the default. Add `"use client"` only where interactivity needs it.
- Every chart and data display shows the unit, seasonal adjustment status and source, following Brand.md's chart conventions.
- Accessibility: semantic HTML, labelled controls, keyboard navigation, and a table or text alternative for every chart.

---

## 5. Testing

| Area | Requirement |
|---|---|
| Coverage threshold | **80%** minimum, enforced in CI for backend (pytest-cov) and frontend (Vitest). Ingestion and validation code should be well above this. |
| Ingestion parsers | Tested against **saved sample files** from ABS and RBA in `tests/fixtures/`. Unit tests make no network calls. |
| Transformations (% change, rebasing) | Checked against hand-calculated values, including edge cases: first period, gaps and revisions. |
| Comparison compatibility | A test for each rule (frequency, unit, seasonal adjustment) and each predefined pair. |
| LLM validator | Tests with correct, incorrect and borderline (rounding) claims. The LLM is mocked in unit tests. |
| API | Endpoint tests via FastAPI `TestClient` against a test database. |
| Frontend | Vitest and Testing Library for components. Playwright end-to-end test of the main user journey (PLAN.md §10). |

**Tests are part of the change.** A bug fix includes a test that fails without the fix.

---

## 6. Git workflow ✅

### 6.1 Branches

- `main` is always deployable and protected. No direct pushes.
- Branch names follow the `<type>/<short-description>` pattern, e.g. `feat/abs-cpi-ingestion` or `fix/quarterly-period-alignment`.

### 6.2 Conventional Commits

```
<type>(<optional scope>): <imperative summary, ≤ 72 chars>

<optional body: what and why>
```

- **Types:** `feat`, `fix`, `docs`, `refactor`, `test`, `chore`, `ci`, `perf`, `build`.
- **Scopes (suggested):** `ingest`, `api`, `ui`, `brief`, `llm`, `db`, `docs`.
- A breaking change is marked with `!` (e.g. `feat(api)!: …`).

### 6.3 Pull requests

- Every change merges into `main` through a pull request. CI must pass first.
- PR checklist:
  - [ ] Tests added or updated
  - [ ] Lint, type checks and tests pass locally
  - [ ] Docs updated if behaviour or a decision changed
  - [ ] Data changes: spot-checked against the published source
- Squash-merge, with the PR title written as a Conventional Commit.

---

## 7. Security and secrets

- Secrets (DB URL, OpenRouter key) live only in `.env` (already git-ignored) and in host or CI secrets. `.env.example` lists the keys with no values.
- No credentials in code, tests, fixtures or logs.
- Dependencies are pinned through lock files (`backend/uv.lock`, `frontend/pnpm-lock.yaml`).
- Respect source terms: attribute ABS and RBA data as their licences require.

---

## 8. Documentation

- Any change to scope, a decision or the stack updates the relevant file in `docs/` in the same PR.
- Public API endpoints carry FastAPI summaries and descriptions. The OpenAPI docs are the reference.
- README covers setup, how to run, how to test and how to ingest.

---

## 9. Open items

| # | Item |
|---|---|
| — | None. Coverage (80%) and package managers (uv, pnpm) are decided. |
