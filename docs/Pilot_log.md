# EconBrief — Pilot Log

The record of Phase 5: the creator using EconBrief for real research (PLAN.md §13, D7). It answers the acceptance checklist in Spec.md §8 and the questions in PLAN.md §11.

Fill it in as you work, not afterwards. Log what went badly as carefully as what went well: friction is the most useful result of the pilot. Leave a field blank rather than guess.

This file is in the repository, so leave out anything confidential about your research.

---

## 1. Before you start

- [ ] Back up the database: `uv run python -m app.backup` (from `backend/`).
- [ ] When the ABS API is back (expected 4 January 2027), run ingestion and then the spot check. Record the result:

| Date | Series ingested | Spot checks passed | Warnings to look into |
|---|---|---|---|
| | | | |

---

## 2. Research sessions

Aim for 3–5 real questions, ideally covering all four themes. For the time in your previous workflow, use a real past task or do the same task both ways. Say which.

Copy this block for each session:

### Session 1

| | |
|---|---|
| Date | |
| Research question | |
| Theme(s) | |
| Indicators and comparisons used | |
| Time in EconBrief (minutes) | |
| Time in previous workflow (minutes) | |
| How the previous time was measured | |
| Did it answer the question? | |
| What you had to leave EconBrief for | |

**What helped:**

**Friction** (what slowed you down, and where):

**Would you use it for this again, and why?**

---

## 3. A brief for each theme

Export each one to Markdown and PDF, open both files, and check the figures against the source.

| Theme | Brief title | Markdown | PDF | Figures checked | Problems |
|---|---|---|---|---|---|
| Inflation and prices | | [ ] | [ ] | [ ] | |
| Employment and the labour market | | [ ] | [ ] | [ ] | |
| Economic growth | | [ ] | [ ] | [ ] | |
| Interest rates and monetary policy | | [ ] | [ ] | [ ] | |

---

## 4. Error log

Every wrong figure, label, definition, note or link, however small. A wrong figure is the most serious kind (Code_standards.md §1), so fix it before going on.

| # | Date | Kind (data, guidance, AI draft, interface) | Where | What was wrong | What the source says (with link) | Fixed in |
|---|---|---|---|---|---|---|
| | | | | | | |

---

## 5. Results

Fill this in after the sessions, using the evidence above.

| Dimension (PLAN.md §11) | Question | Finding | Evidence (session or error number) |
|---|---|---|---|
| Data discovery | Can you find relevant indicators efficiently? | | |
| Data reliability | Are observations accurate and traceable to their sources? | | |
| Data usability | Can you explore and compare indicators without unnecessary effort? | | |
| Analytical quality | Are definitions, explanations and methodological notes accurate? | | |
| Research usefulness | Does it make economic investigation easier? | | |
| Reporting | Can you produce useful, evidence-backed briefs? | | |
| User satisfaction | Would researchers and economists use it in their work? | | |

**Limits of this evidence:** the creator is the only person who has validated the pilot, so it cannot show whether other researchers would find EconBrief useful (D7).

---

## 6. Decision

**Go / iterate / stop:**

**Date:**

**Reasons:**

**What to do first in the next phase:**
