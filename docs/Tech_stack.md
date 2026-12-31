# EconBrief — Tech Stack

**Version:** 0.1 (pilot) · **Last updated:** 25 December 2026
**Related:** [PLAN.md](PLAN.md) · [Spec.md](Spec.md) · [Code_standards.md](Code_standards.md)

Every choice below has a status:

- ✅ **Confirmed:** decided by the product owner.
- 🟡 **Proposed:** a recommendation awaiting confirmation. It does not change the scope.
- ⬜ **Open:** not decided. It must be settled by the date shown.

---

## 1. Overview

```
ABS Data API (SDMX) ──┐
                      ├─► Ingestion (Python CLI, on demand) ─► SQLite ─► FastAPI ─► Next.js frontend
RBA tables (CSV/XLSX)─┘                                          ▲             │
                                                                 │             ├─► Brief export (MD / PDF / PNG / SVG / CSV)
                                                                 └── OpenRouter LLM (factual drafting, validated)
```

| Layer | Choice | Status |
|---|---|---|
| Frontend | Next.js + TypeScript | ✅ |
| Backend API | Python + FastAPI | ✅ (existing skeleton in `backend/app`) |
| Database | SQLite (local file) | ✅ |
| Hosting | Local only for the pilot. Production deployment decided later. | ✅ |
| LLM access | OpenRouter, frontier models | ✅ |
| LLM client library | OpenAI SDK | ✅ |
| Default LLM model | GPT-6.2 Sol | ✅ |

---

## 2. Backend

| Concern | Choice | Status | Notes |
|---|---|---|---|
| Language | Python 3.14 | ✅ | `requires-python = ">=3.14"` |
| Web framework | FastAPI | ✅ | Matches `backend/app/{api,models,schemas,services}` |
| Validation and schemas | Pydantic v2 | 🟡 | Comes with FastAPI |
| ORM | SQLAlchemy 2.x (typed, `Mapped[...]`) | ✅ | |
| Migrations | Alembic | ✅ | `backend/alembic/` |
| HTTP client (ingestion) | httpx | ✅ | Timeouts, plus retries on network errors and 429/5xx |
| Excel export | openpyxl | ✅ | Comparison workbooks (Spec.md COMP-6). Confirmed 24 December 2026. |
| Parsing | Python standard library `csv` | ✅ | ABS: SDMX-CSV from the Data API. RBA: CSV statistical tables. pandas was not needed. |
| Templating (briefs) | None | ✅ | Markdown is built in Python (`briefs.py`). Jinja2 is not needed, as PDF comes from the browser. |
| Chart images | vl-convert-python | ✅ | PNG and SVG from the shared Vega-Lite spec. Confirmed 25 December 2026. |
| PDF text extraction | pypdf | ✅ | For PDF sources (Spec.md §5.9). Confirmed 30 December 2026, not installed yet. |
| File uploads | python-multipart | ✅ | Needed by FastAPI for uploads. Confirmed 30 December 2026, not installed yet. |
| Settings | pydantic-settings, reading `.env` | 🟡 | `.env.example` already exists |
| Package manager | uv (`backend/pyproject.toml`, `backend/uv.lock`) | ✅ | |

### 2.1 Ingestion

- A Python CLI (e.g. `python -m app.ingest --source abs --series <id>`) that is **idempotent**: re-running it never creates duplicate data.
- **Freshness target:** ≤ 1 business day after an official release ✅ (Spec.md NFR-2), so ingestion runs once per weekday.
- **Scheduling:** ✅ Manual for the pilot. The creator runs the ingestion command on release days. Automate it once production hosting is decided (T4).
- Every run is logged: source, series, rows added and revised, status, and duration.
- There is one parser module per source, so a change in one source's format breaks only that parser.

---

## 3. Frontend

| Concern | Choice | Status | Notes |
|---|---|---|---|
| Framework | Next.js (App Router) | ✅ | |
| Language | TypeScript, strict mode | ✅ | See Code_standards.md |
| Styling | Tailwind CSS v4 | ✅ | Design tokens come from Brand.md once there is a visual identity |
| Charts | Vega-Lite (via `react-vega`) | ✅ | See 3.1 |
| Data fetching | TanStack Query | ✅ | Caching and loading states for API calls. Confirmed 21 December 2026. |
| API types | Generated from FastAPI's OpenAPI schema (`openapi-typescript`) | ✅ | Keeps frontend and backend types in sync. Run `pnpm gen:api` after changing a backend schema. Confirmed 21 December 2026. |
| Package manager | pnpm | ✅ | |

### 3.1 Why Vega-Lite (proposed)

Briefs need the **same chart** in the browser (interactive) and in exports (PNG, SVG, PDF). With Vega-Lite, the backend builds one JSON chart spec. The frontend renders it with `react-vega`, and the backend renders it to static images with `vl-convert-python`. So there is one chart definition, identical output, and no headless browser.

**Alternatives:** Recharts or ECharts, which give more control in React. They would need a second rendering path, such as a headless browser, for PDF and image export.

---

## 4. Brief export

| Format | Approach | Status |
|---|---|---|
| Markdown | Built in Python. A zip with the chart (PNG, SVG) and data (CSV) beside it | ✅ |
| PDF | Print stylesheet and the browser's "Save as PDF". WeasyPrint was not chosen: on Windows it needs separate system libraries. | ✅ (25 December 2026) |
| PNG / SVG (charts) | `vl-convert-python` from the shared Vega-Lite spec | ✅ |
| CSV (data) | Observations plus a metadata header: source, series ID, retrieval date, unit, seasonal adjustment | 🟡 |

The format scope (fixed template plus exports) is ✅ confirmed in PLAN.md, decision D6.

---

## 5. AI component (factual drafting)

**Scope:** ✅ Confirmed (PLAN.md, decision D8). Today the LLM drafts **only** the "What the data shows" section of a brief. Readings guided by written tenets were approved on 30 December 2026 and are not in the app yet, only in a test script (Spec.md §5.8). Every figure it states is checked against the database, and the user reviews and edits the draft.

| Concern | Choice | Status |
|---|---|---|
| Provider gateway | OpenRouter (an OpenAI-compatible API) | ✅ |
| Model class | Frontier models | ✅ |
| Client library | The OpenAI SDK pointed at OpenRouter. Drafting is one structured call followed by our own checker, so LangChain's extra parts would go unused. | ✅ (25 December 2026) |
| Default model | GPT-6.2 Sol (`openai/gpt-6.2-sol`), chosen from the comparison below. `LLM_MODEL` overrides it. | ✅ (25 December 2026) |
| Budget | US$10 to start, as a spending limit on the OpenRouter key | ✅ (25 December 2026) |
| Data sent | The brief's figures and their labels only, to any provider OpenRouter picks, as the figures are public. Never the user's text. For readings, passages from a PDF may also be sent with the user's consent for that file (Spec.md SRC-3). Still to check: how to limit these requests to providers that do not keep data. | ✅ (25 December 2026, extended 30 December 2026) |
| Output format | Structured output (JSON schema) of separate claims, each listing the figures and periods it relies on | ✅ |
| Validation | Deterministic checker: each figure in a claim must match a stored value or a computed change (within rounding). Periods, directions and wording are checked too. Any claim that cannot be confirmed is left out. | ✅ |
| Traceability | Store the model ID, prompt version, input data hash and validation result with each draft (`llm_draft` table) | ✅ |

**Model comparison, 25 December 2026** (`app/compare_models.py`). Six models each drafted 12 briefs three times (216 drafts, US$3.25), with the same prompt and low reasoning effort. To pass, 95% of a model's claims had to be confirmed by the checker. The creator then rated the clarity of six drafts from each model that passed, without knowing which model wrote them.

| Model | Claims confirmed | First score | Clarity (of 5) | US cents a draft | Median seconds |
|---|---:|---:|---:|---:|---:|
| Gemini 4 Neon | 99.5% | 96.3% | 4.50 | 5.8 | 26 |
| Claude Sonnet 5.6 | 95.5% | 90.5% | 4.33 | 1.8 | 6 |
| **GPT-6.2 Sol** | 97.8% | 91.2% | 4.17 | 0.8 | 8 |
| GPT-6.1 Terra | 96.8% | 96.8% | 4.00 | 0.4 | 8 |
| DeepSeek V4.1 Flash | 92.7% | 78.5% | not rated | 0.1 | 12 |
| Claude Haiku 5.5 | 61.5% | 49.7% | not rated | 0.1 | 4 |

- The "first score" is from before faults in the checker were fixed. It had been rejecting correct sentences, so the same drafts were scored again. Sonnet and Sol pass only on the second score.
- Six ratings a model is a small sample, and the top scores are close. Gemini 4 Neon led on both measures and was the default at first. The creator then chose GPT-6.2 Sol, which costs about a seventh as much a draft and is about three times as fast.
- Usefulness was rated 3 of 5 for every draft rated, as drafts state facts and leave out implications by design (PLAN.md, D8).

---

## 6. Data and hosting

| Concern | Choice | Status |
|---|---|---|
| Database | SQLite file at `data/econbrief.db` (git-ignored), configurable via `DATABASE_URL` | ✅ |
| Docker | Not used | ✅ |
| Backend hosting | Local only during the pilot | ✅ |
| Frontend hosting | Local only during the pilot | ✅ |
| Secrets | Host environment variables and GitHub Actions secrets. Never committed. | 🟡 |
| Brief storage | In the local SQLite database, beside the data | ✅ (25 December 2026) |

**SQLite constraints to plan for:** SQLite has no exact decimal type, so observation values are stored as decimal text through a SQLAlchemy type (Code_standards.md §3.3). Writes are single-writer, which suits one ingestion process. Moving to a hosted database later is a SQLAlchemy URL change plus a data migration.

---

## 7. Quality tooling

| Concern | Choice | Status |
|---|---|---|
| Python lint and format | Ruff | ✅ |
| Python types | mypy, strict | ✅ |
| TS lint and format | ESLint + Prettier | ✅ |
| TS types | `tsc --noEmit`, strict | ✅ |
| Python tests | pytest + pytest-cov | ✅ |
| Frontend tests | Vitest + Testing Library | ✅ |
| End-to-end tests | Playwright, covering the main user journey (PLAN.md §10), on synthetic data | ✅ (`frontend/e2e/`, approved 28 December 2026) |
| Pre-commit hooks | `pre-commit` running Ruff, mypy, ESLint and Prettier | ✅ (`.pre-commit-config.yaml`) |
| CI | GitHub Actions: lint, type-check, test, coverage gate, build, end-to-end test | ✅ (`.github/workflows/ci.yml`) |
| Coverage threshold | 80% (backend and frontend) | ✅ |

---

## 8. Open items

| # | Item | Decide by |
|---|---|---|
| T1 | ~~LLM client library~~: decided, OpenAI SDK | — |
| T2 | ~~Default LLM model~~: decided, GPT-6.2 Sol | — |
| T3 | ~~Database provider~~: decided, SQLite | — |
| T4 | Production hosting (frontend, backend, database) | After the pilot |
| T5 | ~~Brief storage model~~: decided, local database | — |
| T6 | ~~Confirm uv, pnpm, Vega-Lite, Tailwind~~: confirmed | — |
| T7 | ~~Scheduled ingestion~~: decided, run manually during the pilot | — |
