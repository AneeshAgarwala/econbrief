# EconBrief — Pilot Roadmap

**Version:** 0.1 · **Last updated:** 25 December 2026
**Related:** [PLAN.md](PLAN.md) §12 · [Spec.md](Spec.md) · [Architecture.md](Architecture.md) · [Data_catalogue.md](Data_catalogue.md)

This document breaks the phases in PLAN.md §12 into tasks. Each task lists the Spec.md requirement IDs it delivers. Each phase has an **exit criterion**: the next phase starts only once it is met.

> **Timing:** no dates are set yet. ⬜ Add target dates per phase once the time you can give the project is known.

---

## Phase 0: Setup and decisions ✅

Completed 17 December 2026.

- [x] Settle the open items that block Phase 1:
  - [x] Database: SQLite, local only for the pilot (replaces the managed Postgres plan, T3)
  - [x] Freshness target: ≤ 1 business day (Spec.md NFR-2)
  - [x] Confirm uv, pnpm, Vega-Lite and Tailwind. Python 3.14.
  - [x] Coverage threshold: 80% (C1)
- [x] Set up the backend: `backend/pyproject.toml` (uv), Ruff, mypy strict, pytest with coverage gate, `/health` endpoint
- [x] Set up the frontend: Next.js 16 + TypeScript strict, Tailwind v4, ESLint (type-checked), Prettier, Vitest
- [x] ~~Docker Compose with local Postgres~~: not needed with SQLite
- [x] GitHub Actions CI: lint, type-check, test with 80% coverage gate, frontend build
- [x] Pre-commit hooks
- [x] PR template
- [ ] Protect `main`: waiting for the GitHub CLI to be installed and authenticated
- [x] Fill in `.env.example`

**Exit:** CI passes on an empty "hello world" backend and frontend, and Phase 1's blocking decisions are recorded. *(Local checks pass. CI will first run when the branch is pushed.)*

## Phase 1: Product foundation (data) ✅

Completed 18 December 2026.

- [x] Verify every indicator in Data_catalogue.md. Final list: 26 indicators, 46 series. → S1
- [x] Settle the CPI question: quarterly is canonical, monthly is a labelled extra
- [x] Record the ABS and RBA licences and attribution wording (both CC BY 4.0) → DATA-6
- [x] Data model and first Alembic migration (Architecture.md §3)
- [x] ABS ingestion parser, with saved fixtures and tests → DATA-1
- [x] RBA ingestion parser, with saved fixtures and tests → DATA-1
- [x] Release-based storage of revisions → DATA-2, DATA-3
- [x] Validation at ingestion → DATA-4
- [x] Ingestion run log → DATA-5
- [x] Single command that ingests every pilot series, run manually (T7): `python -m app.ingest`. `--last-run` shows the last run.
- [x] Spot-check script: latest stored values vs the published source → NFR-1 (`python -m app.spotcheck`)

**Exit:** all pilot series are ingested automatically, and 100% of spot checks pass. *(Met: 46/46 series ingested and matching, 18 December 2026.)*

---

## Phase 2: Data exploration

- [x] Catalogue and theme API, plus pages → DISC-1
- [x] Search → DISC-2 (name, description, theme and curated keywords in `catalogue_data.SEARCH_KEYWORDS`)
- [x] Indicator page: metadata, latest value, source links → DISC-3. Methodology links wait for verified URLs (GUID-4, Phase 3).
- [x] Show values at their published precision (`display_value`, Brand.md §3.2)
- [x] Time-series chart with range presets (5y, 10y, 20y, all) and a custom range → EXPL-1. The backend builds the Vega-Lite spec (`services/charts.py`).
- [x] Data table → EXPL-2
- [x] CSV download with metadata header → EXPL-3
- [x] Seasonal adjustment switch → EXPL-4
- [x] Transformations: level, % change on previous period, % change on a year earlier → EXPL-5 (`services/transforms.py`; indexes and levels only)
- [x] Confirm the predefined comparisons (S2) and build them → COMP-1, COMP-2, COMP-3 (four comparisons, Spec.md §5.3.1; `services/comparisons.py`, page `/comparisons/[id]`)
- [x] Compare chosen series of the same type, with Excel export → COMP-5, COMP-6 (added to the pilot on 24 December 2026; `services/custom_comparisons.py`, `services/workbook.py`, page `/compare`)
- [x] Apply the chart conventions from Brand.md §6: title, subtitle, source line, unit axis, one highlight colour, alt text, data table, direct labels and dual-axis warnings. Series break annotations come with EXPL-6 (Phase 3).

**Exit:** steps 1–5 of the user journey in PLAN.md §10 work end to end in the deployed app. *(Checked in Chrome against the local app, 24 December 2026: all five steps work. The methodology part of step 2 is limited to metadata and source links until GUID-4 in Phase 3.)*

---

## Phase 3: Economic guidance

- [x] Guidance content model and API → GUID-1 (`services/guidance_data.py`, `services/guidance.py`; defined in code, like the comparisons)
- [x] Draft the metadata and context paragraph for every indicator, following Brand.md §3–4 → GUID-2. GUID-3 is met only once the self-review below is done.
- [x] Draft context notes for each predefined comparison → COMP-4 (also awaiting self-review)
- [x] Links to official explanatory notes → GUID-4
- [x] Annotate series breaks on single-series charts (Data_catalogue.md §4) → EXPL-6. Missing periods now break the line in every chart.
- [x] Fixes from the build review of 24 December 2026: missing CPI breaks, price bases, precision, newer monthly figures, narrow-screen charts, safer ingestion, backups, search, citations and accessibility
- [ ] Recheck the ABS links once the ABS website is back (expected 4 January 2027). They were read as archived copies on 24 December 2026.
- [ ] When the ABS API is back: back up, run ingestion, then run the spot check, which now covers 8 periods per series. Look into any large-revision or withdrawal warnings.
- [ ] Self-review every guidance block against its official source and log any corrections. Set `reviewed_on` on each block (`guidance_data.py`, `comparisons_data.py`) to remove its draft notice.

**Exit:** every indicator and comparison has guidance, checked against official explanatory notes, with no known errors outstanding.

---

## Phase 4: Indicator briefs

- [x] Settle brief storage (T5 / S3): the local database
- [x] Brief assembly from the fixed template → BRIEF-1, BRIEF-2
- [x] Brief editor → BRIEF-3
- [x] Markdown and PDF export → BRIEF-4 (PDF through the browser's print dialog)
- [x] Chart PNG/SVG export → BRIEF-5
- [x] Save and reopen → BRIEF-6
- [x] Several series in a brief, and one combined table → BRIEF-7, COMP-7 (added 25 December 2026; no limit on series)
- [x] Move charts and tables within a brief → BRIEF-8 (added 28 December 2026)
- [x] AI factual drafting:
  - [x] Settle the LLM client library and default model (T1, T2) and the budget (S5): OpenAI SDK, GPT-6.2 Sol, US$10
  - [x] Structured-output drafting through OpenRouter → AI-1
  - [x] Deterministic claim validator, with tests → AI-2
  - [x] Banned-phrase and causal-language guard → AI-3
  - [x] Labelling in the interface → AI-4
  - [x] Draft traceability records → AI-5

**Exit:** the full user journey in PLAN.md §10 completes, including the exported brief. No AI-drafted claim that fails validation ever reaches the interface.

---

## Phase 5: Pilot validation (by the creator, D7)

- [ ] Use EconBrief for 3–5 real research questions. Log time taken and friction points against your previous workflow, in `Pilot_log.md`.
- [ ] Produce at least one brief per theme and export each one.
- [ ] Review the error log (data and guidance) and fix the issues.
- [x] Playwright end-to-end test of the main user journey, plus a brief for each theme, in CI (`frontend/e2e/`, on synthetic data)
- [x] Template for the pilot log (`docs/Pilot_log.md`)
- [x] Visual identity, brought forward from Phase 6 at the creator's request: one olive theme and a logo for every page and chart (Brand.md §7)
- [ ] Test AI readings beside the pilot, with no interface (D8, changed 30 December 2026):
  - [x] Draft the tenets of nine schools → LENS-1 (`docs/Economic_schools.md`)
  - [x] Revise the draft after an outside review: scope, labels, data limits and reading structure (version 0.4)
  - [x] Creator's review: check each school against its sources and set its `Reviewed on` date (all nine, 30 December 2026)
  - [x] Test script (`app/compare_schools.py`). It drafts reviewed schools only. → LENS-2
  - [x] Draft the readings, then blind ratings by the creator → LENS-2 (31 December 2026: all recognised, none beat the control on usefulness; the creator kept all nine, see PLAN.md D8)
- [ ] Write up the pilot results against PLAN.md §11
- [ ] Record a go / iterate / stop decision for the product phase (D0)

**Exit:** every item in the pilot acceptance checklist (Spec.md §8) is complete.

---

## Phase 6: Expansion (after the pilot)

These depend on the Phase 5 outcome:

- Deferred themes: external sector, housing, population
- Comparing chosen series of different types (extends COMP-5)
- Topic-based research briefs
- PDF sources in briefs: attach, search and quote → SRC-1 to SRC-4
- Possible readings in briefs, for all nine schools, as a starting point for exploring other views → LENS-3 to LENS-7
- More ABS and RBA series, including possible proxies for data the schools need (Economic_schools.md §1). Each is verified first (Data_catalogue.md §5), and a reading that uses a proxy says what it leaves out (R-10).
- Validation by outside economists

---

## Dependency summary

```mermaid
flowchart LR
    P0[Phase 0 Setup] --> P1[Phase 1 Data]
    P1 --> P2[Phase 2 Exploration]
    P2 --> P3[Phase 3 Guidance]
    P2 --> P4[Phase 4 Briefs]
    P3 --> P4
    P4 --> P5[Phase 5 Validation]
    P5 --> P6[Phase 6 Expansion]
```
