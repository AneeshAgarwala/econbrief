# EconBrief — Tech Stack

**Version:** 0.1 (pilot) · **Last updated:** 17 December 2026
**Related:** [PLAN.md](PLAN.md) · [Spec.md](Spec.md) · [Code_standards.md](Code_standards.md)

Every choice below has a status:

- ✅ **Confirmed:** decided by the product owner.
- 🟡 **Proposed:** a recommendation awaiting confirmation. It does not change the scope.
- ⬜ **Open:** not decided. It must be settled by the date shown.

---

## 1. Overview

```
ABS Data API (SDMX) ──┐
                      ├─► Ingestion (Python CLI, scheduled) ─► PostgreSQL ─► FastAPI ─► Next.js frontend
RBA tables (CSV/XLSX)─┘                                          ▲             │
                                                                 │             ├─► Brief export (MD / PDF / PNG / SVG / CSV)
                                                                 └── OpenRouter LLM (factual drafting only, validated)
```

| Layer | Choice | Status |
|---|---|---|
| Frontend | Next.js + TypeScript | ✅ |
| Backend API | Python + FastAPI | ✅ (existing skeleton in `backend/app`) |
| Database | PostgreSQL, free-tier managed cloud | ✅ |
| Hosting | Free-tier cloud | ✅ approach · ⬜ providers |
| LLM access | OpenRouter, frontier models | ✅ |
| LLM client library | LangChain or the OpenAI SDK | ⬜ Open (before Phase 3) |
| Default LLM model | — | ⬜ Open (before Phase 3) |

---

## 2. Backend

| Concern | Choice | Status | Notes |
|---|---|---|---|
| Language | Python 3.12 | 🟡 | Any version from 3.11 up works with everything below |
| Web framework | FastAPI | ✅ | Matches `backend/app/{api,models,schemas,services}` |
| Validation and schemas | Pydantic v2 | 🟡 | Comes with FastAPI |
| ORM | SQLAlchemy 2.x (typed, `Mapped[...]`) | 🟡 | |
| Migrations | Alembic | 🟡 | |
| HTTP client (ingestion) | httpx | 🟡 | Timeouts and retries required |
| Parsing | pandas + openpyxl | 🟡 | ABS: request SDMX-CSV from the Data API. RBA: CSV/XLSX statistical tables. |
| Templating (briefs) | Jinja2 | 🟡 | One template set for both Markdown and HTML/PDF |
| Settings | pydantic-settings, reading `.env` | 🟡 | `.env.example` already exists |
| Package manager | uv (`pyproject.toml`) | 🟡 | Would replace the empty `requirements.txt`. With pip instead, keep `requirements.txt`. |

### 2.1 Ingestion

- A Python CLI (e.g. `python -m app.ingest --source abs --series <id>`) that is **idempotent**: re-running it never creates duplicate data.
- **Scheduling:** GitHub Actions cron 🟡. It's free, needs no always-on worker, and fits free-tier hosting.
- Every run is logged: source, series, rows added and revised, status, and duration.
- There is one parser module per source, so a change in one source's format breaks only that parser.

---

## 3. Frontend

| Concern | Choice | Status | Notes |
|---|---|---|---|
| Framework | Next.js (App Router) | ✅ | |
| Language | TypeScript, strict mode | ✅ | See Code_standards.md |
| Styling | Tailwind CSS | 🟡 | Design tokens come from Brand.md once there is a visual identity |
| Charts | Vega-Lite (via `react-vega`) | 🟡 | See 3.1 |
| Data fetching | TanStack Query | 🟡 | Caching and loading states for API calls |
| API types | Generated from FastAPI's OpenAPI schema (`openapi-typescript`) | 🟡 | Keeps frontend and backend types in sync |
| Package manager | pnpm | 🟡 | |

### 3.1 Why Vega-Lite (proposed)

Briefs need the **same chart** in the browser (interactive) and in exports (PNG, SVG, PDF). With Vega-Lite, the backend builds one JSON chart spec. The frontend renders it with `react-vega`, and the backend renders it to static images with `vl-convert-python`. So there is one chart definition, identical output, and no headless browser.

**Alternatives:** Recharts or ECharts, which give more control in React. They would need a second rendering path, such as a headless browser, for PDF and image export.

---

## 4. Brief export

| Format | Approach | Status |
|---|---|---|
| Markdown | Jinja2 template, with charts as linked or embedded SVG | 🟡 |
| PDF | Jinja2 HTML template → WeasyPrint | 🟡 |
| PNG / SVG (charts) | `vl-convert-python` from the shared Vega-Lite spec | 🟡 |
| CSV (data) | Observations plus a metadata header: source, series ID, retrieval date, unit, seasonal adjustment | 🟡 |

The format scope (fixed template plus exports) is ✅ confirmed in PLAN.md, decision D6.

---

## 5. AI component (factual drafting)

**Scope:** ✅ Confirmed (PLAN.md, decision D8). The LLM drafts **only** the "What the data shows" section of a brief. Every figure it states is checked against the database, and the user reviews and edits the draft.

| Concern | Choice | Status |
|---|---|---|
| Provider gateway | OpenRouter (an OpenAI-compatible API) | ✅ |
| Model class | Frontier models | ✅ |
| Client library | LangChain (`ChatOpenAI` pointed at OpenRouter) **or** the plain OpenAI SDK | ⬜ Open |
| Default model | Set by `LLM_MODEL` in the environment. Final choice to be made. | ⬜ Open |
| Output format | Structured output (JSON schema) of separate claims, each referring to an observation ID | 🟡 |
| Validation | Deterministic checker: each figure in a claim must match a stored value or a computed change (within rounding). Any unmatched claim is rejected. | 🟡 |
| Traceability | Store the model ID, prompt version, input data hash and validation result with each draft | 🟡 |

**Two things to settle before Phase 3:**

1. The client library. LangChain adds framework features and is a good portfolio signal. The OpenAI SDK has fewer dependencies and is enough for a single structured-output call.
2. The default model. One option is to compare 2–3 frontier models on real drafting tasks, using the validator's pass rate as the measure.

---

## 6. Data and hosting

| Concern | Choice | Status |
|---|---|---|
| Production database | Managed PostgreSQL, free tier (e.g. Neon or Supabase) | ✅ approach · ⬜ provider |
| Local database | PostgreSQL via Docker Compose | 🟡 |
| Backend hosting | Free tier (e.g. Render, Fly.io or Railway) | ✅ approach · ⬜ provider |
| Frontend hosting | Vercel free tier | 🟡 |
| Secrets | Host environment variables and GitHub Actions secrets. Never committed. | 🟡 |
| Brief storage | Server-side, local-only, or export-only | ⬜ Open (PLAN.md D10) |

**Free-tier constraints to plan for:** the backend may sleep when idle (slow first request), the database has storage caps (fine for about 60 series), and scheduled jobs run in GitHub Actions, not on the host.

---

## 7. Quality tooling

| Concern | Choice | Status |
|---|---|---|
| Python lint and format | Ruff | ✅ |
| Python types | mypy, strict | ✅ |
| TS lint and format | ESLint + Prettier | ✅ |
| TS types | `tsc --noEmit`, strict | ✅ |
| Python tests | pytest + pytest-cov | 🟡 |
| Frontend tests | Vitest + Testing Library | 🟡 |
| End-to-end tests | Playwright, covering the main user journey (PLAN.md §10) | 🟡 |
| Pre-commit hooks | `pre-commit` running Ruff, mypy, ESLint and Prettier | 🟡 |
| CI | GitHub Actions: lint, type-check, test, coverage gate | 🟡 |
| Coverage threshold | See Code_standards.md | ⬜ Open |

---

## 8. Open items

| # | Item | Decide by |
|---|---|---|
| T1 | LLM client library: LangChain or OpenAI SDK | Before Phase 3 |
| T2 | Default LLM model through OpenRouter | Before Phase 3 |
| T3 | Database provider (Neon, Supabase or other) | Phase 1 |
| T4 | Backend host (Render, Fly.io, Railway or other) | Phase 2 |
| T5 | Brief storage model | Phase 4 |
| T6 | Confirm or replace each 🟡 proposal (especially Vega-Lite, uv and Tailwind) | Before Phase 1 |
