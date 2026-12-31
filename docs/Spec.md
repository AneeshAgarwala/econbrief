# EconBrief — Pilot Product Specification

**Version:** 0.1 · **Last updated:** 25 December 2026
**Related:** [PLAN.md](PLAN.md) · [Tech_stack.md](Tech_stack.md) · [Brand.md](Brand.md) · [Code_standards.md](Code_standards.md) · [Architecture.md](Architecture.md) · [Data_catalogue.md](Data_catalogue.md) · [Roadmap.md](Roadmap.md)

**Status key:** ✅ Confirmed · 🟡 Proposed (awaiting confirmation) · ⬜ Open

---

## 1. Purpose and context

This document specifies **what the EconBrief pilot does**. The *why* is in PLAN.md and the *how* is in Tech_stack.md.

**Decisions this spec builds on** (PLAN.md §13):

| Decision | Outcome |
|---|---|
| D0 Purpose | ✅ Portfolio now, product later: built to product quality and validated by the creator during the pilot |
| D1 Workflow wedge | ✅ Interpretation in context is the core differentiator. From data to write-up is the visible payoff. |
| D2 Catalogue size | ✅ 20–30 indicators |
| D3 Themes | ✅ The four existing themes only. External sector, housing and population come after the pilot. |
| D4 Comparison | ✅ Predefined combinations first. Chosen series of the same type were added on 24 December 2026 (COMP-5). |
| D5 Guidance depth | ✅ Structured metadata plus one paragraph per indicator |
| D6 Brief format | ✅ Fixed template plus exports (Markdown, PDF, PNG/SVG, CSV) |
| D7 Validation | ✅ The creator validates during the pilot |
| D8 Role of AI | ✅ Grounded drafting of facts, plus labelled readings guided by written tenets (added 30 December 2026, 5.8) |

---

## 2. Goals and non-goals

### 2.1 Goals

- G1. Researchers can find, chart and download authoritative Australian macroeconomic data from the ABS and RBA in one place.
- G2. Every indicator is shown with its definition, methodology and limitations next to the data.
- G3. Users can compare indicators only in ways that are statistically sound.
- G4. Users can turn an exploration into a cited indicator brief and export it.
- G5. Every figure shown or exported can be traced to its source series and retrieval date.

### 2.2 Non-goals (pilot)

Out of scope for the pilot: international data, forecasting, causal inference, policy recommendations, topic-based briefs, autonomous agents, AI-written interpretation other than the readings in 5.8, user accounts and collaboration, and the themes deferred under D3.

---

## 3. Users

| User | Description | Role in the pilot |
|---|---|---|
| **Product creator** | Economist or researcher building and using EconBrief | The only validator (D7) |
| Economic researcher or economist | The primary target audience | Design target. Not tested during the pilot. |
| Students, analysts | Secondary audiences | Considered in the design (accessible explanations) |

---

## 4. Content scope

### 4.1 Themes ✅

1. Inflation and prices
2. Employment and the labour market
3. Economic growth
4. Interest rates and monetary policy

### 4.2 Indicators ✅

The final, verified list (26 indicators, 46 series), with exact series IDs, is in [Data_catalogue.md](Data_catalogue.md). The table below is the original candidate list, kept for context. The monthly CPI is now a series under each CPI indicator, not a separate indicator, and the housing lending rate is split into outstanding (F6) and standard variable (F5).

| Theme | Candidate indicators | Source |
|---|---|---|
| Inflation and prices | Headline CPI (annual and quarterly change), trimmed mean, weighted median, CPI groups (housing, food and non-alcoholic beverages, transport), monthly CPI, Producer Price Index (final demand) | ABS, RBA (G1) |
| Labour market | Unemployment rate, employment growth, participation rate, underemployment rate, hours worked, Wage Price Index growth, job vacancies | ABS |
| Economic growth | Real GDP growth (q/q, y/y), real GDP per capita, household final consumption expenditure, private business investment, household saving ratio, nominal GDP | ABS National Accounts |
| Interest rates and monetary policy | Cash rate target, outstanding variable housing lending rate, 3-year government bond yield, 10-year government bond yield, 90-day bank bill rate | RBA (F1, F2, F5/F6) |

**Selection criteria:** each series must have authoritative publication, at least 20 years of history where possible, clear metadata, a licence that permits reuse, and ingestion that can be automated.

---

## 5. Functional requirements

Priority: **M** = must, **S** = should, **C** = could.

### 5.1 Discovery (DISC)

| ID | Requirement | Pri | Acceptance criteria |
|---|---|---|---|
| DISC-1 | Browse indicators by theme | M | The home page lists the 4 themes. Each opens a list of its indicators with name, latest value and date. |
| DISC-2 | Search indicators | M | Searching by name, abbreviation or keyword (e.g. "inflation", "CPI", "jobs") returns matching indicators. Results appear in under 1 s for the pilot catalogue. |
| DISC-3 | Indicator page | M | Shows name, description, source institution, latest value with its period, last-updated date, and links to the source and methodology. |
| DISC-4 | Next release date | C | Shows the next scheduled ABS or RBA release for the indicator, where known. |

### 5.2 Exploration (EXPL)

| ID | Requirement | Pri | Acceptance criteria |
|---|---|---|---|
| EXPL-1 | Time-series chart | M | An interactive chart with a date-range selector and preset ranges (5y, 10y, 20y, max). It opens on 10 years, and the full history is one click away. The view is kept in the URL. Follows the chart conventions in Brand.md. |
| EXPL-2 | Data table | M | A table of the observations behind the chart, matching the selected range. |
| EXPL-3 | CSV download | M | The CSV contains the observations plus a metadata header: source, series ID, unit, seasonal adjustment, retrieval date. |
| EXPL-4 | Seasonal adjustment choice | M | Where the source publishes seasonally adjusted, trend and original versions, the user can switch between them. The current choice is always labelled. |
| EXPL-5 | Basic transformations | S | Level, % change on the previous period, % change on a year earlier. The chosen transformation is labelled on the chart and in exports. |
| EXPL-6 | Series break annotations | S | Known breaks and methodology changes are marked on single-series charts with a numbered dashed line, and listed under the source line. Comparison charts do not mark them; each indicator page lists them. |

**EXPL-5 rules (decided 23 December 2026):**

- % changes are offered only for indexes and levels. Series already in per cent (rates, ratios and published % changes) show their level only, with a note saying why: a % change of a rate misleads.
- Each % change compares a period with the period exactly one period or one year earlier, matched by date. If that period has no observation, the period has no value and the chart shows a gap. Nothing is filled.
- Calculated % changes are shown to 1 decimal place, as the ABS and RBA publish them. The CSV also carries the value to 6 decimal places and the release of the comparison period.
- Every calculated value is labelled as calculated by EconBrief from the published values. Because those values are rounded, it can differ slightly from a % change published by the source.

### 5.3 Comparison (COMP)

| ID | Requirement | Pri | Acceptance criteria |
|---|---|---|---|
| COMP-1 | Predefined comparisons | M | From an indicator page, the user can open the predefined comparisons that include it (see 5.3.1). |
| COMP-2 | Native frequencies | M | Series with different frequencies are each plotted at their own frequency and labelled. Nothing is silently resampled. |
| COMP-3 | Unit handling | M | When units differ, the default view converts both to a comparable % change if possible. A dual axis appears only with a visible warning. |
| COMP-4 | Context note | M | Each predefined comparison has a curated note explaining why the pair is commonly compared, and a warning against causal reading. |
| COMP-5 | Compare chosen series | S | On the Compare page, the user filters series by type, frequency, seasonal adjustment and theme, and adds two or more by button or by dragging. There is no upper limit *(changed 25 December 2026; it was four)*. The rules in 5.3.2 are enforced in code, and a series that does not fit shows why. The selection is kept in the URL. |
| COMP-6 | Excel export | S | A comparison of chosen series downloads as an Excel workbook: an About sheet with the provenance of every series, one sheet per series, and a combined sheet only when all frequencies match. Gaps stay blank. |
| COMP-7 | Combined table | S | Series of the same frequency share one table: a row for each period and a column for each series, with "No value" where there is none. Mixed frequencies get one table each. Each series still downloads as CSV with its release details. |

#### 5.3.1 Initial predefined comparisons ✅

Approved 23 December 2026. Defined in `backend/app/services/comparisons_data.py`.

| Comparison | Series (default view) | Axis |
|---|---|---|
| CPI inflation vs cash rate target | Headline CPI annual % change (RBA G1, quarterly, original); cash rate target (monthly average, original) | One % axis |
| Unemployment rate vs Wage Price Index growth | Unemployment rate (monthly, seasonally adjusted); WPI annual % change (quarterly, seasonally adjusted) | One % axis |
| Cash rate target vs variable housing lending rates | Cash rate target; standard variable rate (RBA F5); outstanding variable rate (RBA F6, from July 2019). All monthly, original. | One % axis |
| Real GDP growth vs employment growth | % change on a year earlier, calculated from real GDP (quarterly) and employment (monthly), both seasonally adjusted. A second view shows the levels on two axes with a warning. | One % axis; levels view on two axes |

Headline CPI vs trimmed mean inflation was dropped: the trimmed mean is published only seasonally adjusted and headline annual % change only from original data, and comparisons do not mix seasonal adjustments.

**Comparison rules (decided 23 December 2026), checked in code by `comparisons.check_view` for every view:**

- Every series in a view has the same seasonal adjustment. This applies to predefined comparisons too, not only to COMP-5.
- Each series is shown at its own frequency and labelled with it. Nothing is resampled or aligned.
- Series share one axis when their units are the same or are all per cent (% and % p.a.). Otherwise they are converted to % change; two axes are a fallback for exactly two series in different units, always with a visible warning on the page and in the chart.
- Levels at constant prices (chain volume measures) and at current prices never share an axis, although both are in $ million. Their % changes can be compared. *(Added 25 December 2026.)*
- Lines are labelled directly, or with a legend on a narrow screen. The first series uses the highlight colour; the others use greys, each with its own dash pattern.
- The default range is the shared period: from the first period in which every series has a value.

#### 5.3.2 Comparing chosen series ✅

Approved 24 December 2026. The rules in 5.3.1 apply, and in addition (`services/custom_comparisons.py`):

- Every series has the same type, taken from its measure and unit (`services/series_types.py`): annual % change, quarterly % change, rates and ratios, interest rates, indexes, or levels. Units alone are not enough: annual and quarterly % changes are both in %.
- Two or more series. A chart holds up to four lines, as each needs its own style. A fifth series starts another chart with the same axes.
- Indexes and levels can also be shown as annual % change. Series in different units or price bases are shown only that way. There are no dual axes.
- Every comparison carries a fixed warning against causal reading. Curated notes (COMP-4) are for predefined comparisons only.

### 5.4 Guidance (GUID)

| ID | Requirement | Pri | Acceptance criteria |
|---|---|---|---|
| GUID-1 | Structured metadata | M | Every indicator shows: definition, unit, frequency, seasonal adjustment, source, release timing, known breaks. |
| GUID-2 | Context paragraph | M | Every indicator has one curated paragraph (about 100–150 words) covering why it matters, how it is used, and its main limitation or common misreading. |
| GUID-3 | Human-authored | M | Guidance text is written or reviewed by the creator. It is not generated by the LLM when a user requests it. Until the creator has reviewed a block, it is shown with a draft notice. |
| GUID-4 | Guidance references | S | Each guidance block links to the official explanatory notes it draws on. |

### 5.5 Indicator briefs (BRIEF)

| ID | Requirement | Pri | Acceptance criteria |
|---|---|---|---|
| BRIEF-1 | Create a brief | M | A "Create brief" action on the indicator page, on the Compare page and on a predefined comparison produces a brief using the fixed template (5.5.1). |
| BRIEF-2 | Auto-filled sections | M | Sections 1–4 and 8 fill in automatically from data and guidance. The charts match the user's current view. |
| BRIEF-3 | Editable text | M | The user can edit sections 5–7. Sections 1–4 and 8 can be edited but are flagged if changed. |
| BRIEF-4 | Export: Markdown and PDF | M | Markdown downloads as a zip with every chart (PNG and SVG) and one CSV for each series. PDF comes from the browser's print dialog, which leaves out the controls. Both exports contain every section, chart, source line and reference, and follow the conventions in Brand.md. |
| BRIEF-5 | Export: chart PNG/SVG | M | Any chart can be exported on its own, including its title, subtitle and source line. |
| BRIEF-6 | Save and reopen | M | Briefs are saved in the local database and listed on the Briefs page. A brief keeps the figures, chart and sources it was created with, and says when newer or revised figures exist. |
| BRIEF-7 | Several series | S | The user can add any series to a brief, and remove one while another is left. There is no limit, and frequencies can differ. The rules are in 5.5.2. |
| BRIEF-8 | Move charts and tables | S | The user can move any chart or table to any section, between any two paragraphs, by keyboard or pointer, and can reset the layout. The page, PDF and Markdown show the same order. The rules are in 5.5.3. |

#### 5.5.1 Fixed brief template ✅

1. Indicator overview and definition
2. Latest observation and recent change
3. Historical trend (charts and tables start here, and can be moved: see 5.5.3)
4. Context and methodology
5. **What the data shows** (observed facts; can be AI-drafted, see 5.6)
6. **What it may suggest** (the user's interpretation. The user can insert a labelled reading from 5.8, but AI never writes here directly.)
7. **Limitations and open questions**
8. Sources and references

#### 5.5.2 Briefs with several series ✅

Approved 25 December 2026 (`services/brief_parts.py`):

- An added series covers the brief's date range. Its figures are saved as they are that day, with their own retrieval date. The series already there keep the figures they were saved with.
- Series of the same type and seasonal adjustment share a chart, with up to four lines each. Others get their own chart. A brief made from a comparison keeps that comparison's chart.
- Each series is plotted at its own frequency. Tables follow COMP-7. Nothing is resampled or filled.
- Sections 1–4 and 8 cover every series. A section the user has edited keeps its text, and "Restore original" takes the new version.
- Removing a series clears an AI draft that has not been edited or accepted, as it may describe that series.

#### 5.5.3 Moving charts and tables ✅

Approved 28 December 2026 (`services/brief_parts.py`, `frontend/src/lib/brief-layout.ts`):

- The eight sections keep their order. Charts and tables move whole, and each move is saved at once.
- A place is a section and the number of paragraphs before it. If the text becomes shorter than that, the chart or table goes to the end of the section.
- A series that joins an existing chart or table appears wherever that has been moved. A new chart or table starts at the end of section 3.
- When a chart or table is no longer in the brief, its place is forgotten.
- In the Markdown export, the links to the CSV files stay in section 3.

### 5.6 AI factual drafting (AI)

| ID | Requirement | Pri | Acceptance criteria |
|---|---|---|---|
| AI-1 | Draft section 5 | S | On request, the LLM drafts "What the data shows" using only the stored observations and metadata for the brief. |
| AI-2 | Deterministic validation | M (if AI-1 is built) | Each numeric claim must match a stored value or a computed change, within the published precision. The draft is shown only if every claim passes. Failed claims are removed or the draft is rejected. |
| AI-3 | No interpretation | M (if AI-1 is built) | The draft of section 5 contains no causal, predictive or evaluative language. This is checked by the prompt design and by a list of banned phrases. |
| AI-4 | Labelling | M (if AI-1 is built) | AI-drafted text is labelled until the user edits or accepts it. |
| AI-5 | Traceability | M (if AI-1 is built) | Each draft stores the model ID, prompt version, input data hash and validation result. |

**With several series:** every sentence must name its series, and each figure is checked against the series named before it. One series can be compared with another only for the same period, and only if they measure the same kind of value in the same unit. The size of a difference is stated only in percentage points. Wording that links series, such as "followed", "led", "both" or "in line with", is rejected. The page notes the added cost above six series, but does not stop the draft.

**Drafting flow:**

```
User clicks "Draft from data"
  → backend assembles the observations and metadata (no other context)
  → LLM via OpenRouter returns structured claims [{text, figures: [{kind, shown, period, compared_with}]}]
  → validator checks each claim against the figures saved in the brief
  → all claims pass:  show the draft, labelled "AI-drafted"
  → any claim fails:  drop or reject it, log it, show only what passed (or an error)
  → user edits or accepts
```

### 5.7 Data management (DATA)

| ID | Requirement | Pri | Acceptance criteria |
|---|---|---|---|
| DATA-1 | Automated ingestion | M | One command fetches every pilot series from the ABS Data API and the RBA statistical tables, with no manual steps. Scheduling is manual during the pilot. |
| DATA-2 | Provenance | M | Every observation stores its series ID, source, retrieval timestamp and release tag. |
| DATA-3 | Revisions | M | Revised values create new records and never overwrite. The interface shows the latest release, with an "as of" date. |
| DATA-4 | Validation on ingest | M | Checks unit and frequency consistency, expected ranges, duplicate periods and unexpected gaps. Failures are logged and block publication of that series' update. |
| DATA-5 | Ingestion log | M | Every run records the series, rows added or revised, status and errors. |
| DATA-6 | Attribution | M | Source attribution follows the ABS and RBA licence terms wherever data is shown or exported. |

### 5.8 Possible readings (LENS)

Approved 30 December 2026 (PLAN.md, D8). Not in the app yet. LENS-1 and LENS-2 are done. The creator kept all nine schools on 31 December 2026, although none beat the control on usefulness (results in PLAN.md, D8). The rest waits for the go / iterate / stop decision.

| ID | Requirement | Pri | Acceptance criteria |
|---|---|---|---|
| LENS-1 | Written tenets | M | Each school has a scope, numbered tenets, how it reads each theme, what it rejects, its blind spots and its sources, in Economic_schools.md. Each tenet is labelled with its source check and its standing in the school. Each theme separates what the figures show, how the school might read them, and what cannot be tested. The app reads that file, offers a school only once the creator has set its review date, and withholds any tenet not marked `verified`. |
| LENS-2 | Test before building | M | A script drafts readings for each school, and for a control with no school, on the same briefs. The creator rates them with the names hidden. A school goes into the app only if its reasoning can be recognised. Its usefulness beside the control is recorded, but does not decide (changed by the creator on 31 December 2026, after the results; before that, a school also had to beat the control). |
| LENS-3 | Choose a school | M | The user picks one or two schools. Two are shown side by side, on the same figures. |
| LENS-4 | Cited inference | M | Every inference cites at least one tenet of the chosen school, which the user can open. Each reading has the six parts set in Economic_schools.md §1: observation, interpretation, tenets, limitations, what would weaken it, and strength. Strength is never more than "Consistent". If no tenet applies, it says that the school offers no clear reading. |
| LENS-5 | Checks | M | Code confirms that all six parts are present, tenet IDs belong to the chosen school, figures match the brief, and quotes match the PDF page exactly. It rejects forecasts, policy advice and unhedged causal claims. The panel says that the economics itself has not been checked. |
| LENS-6 | Kept apart | M | Readings sit in a labelled panel, apart from section 5. Nothing enters section 6 unless the user inserts it, and the label stays on it in exports. |
| LENS-7 | Traceability | M | Each reading stores the model ID, prompt version, input data hash, check results, school, and a hash of the tenets used. |

### 5.9 PDF sources (SRC)

Approved 30 December 2026. Not built yet: it waits for the go / iterate / stop decision.

| ID | Requirement | Pri | Acceptance criteria |
|---|---|---|---|
| SRC-1 | Attach a PDF | M | The user can attach PDFs that contain text to a brief. A scanned PDF is refused with a clear message. Files and page text are kept in the local database, so backups include them. |
| SRC-2 | Search and quote | M | The user can search the attached PDFs and insert a quote with its page number. The PDF joins the references. This works without AI. |
| SRC-3 | Consent | M | Before a file's text is first sent to the model, the app says where it goes and asks. Consent is given for each file and recorded. |
| SRC-4 | Untrusted text | M | PDF text is treated as data. The model has no tools, and instructions inside a PDF are not followed. Tests include a hostile PDF. |

---

## 6. Non-functional requirements

| ID | Area | Requirement |
|---|---|---|
| NFR-1 | Accuracy | 100% of spot-checked latest values match the published source. |
| NFR-2 | Freshness | ✅ New official releases are available in EconBrief within 1 business day. During the pilot this depends on the creator running the ingestion command (Tech_stack.md T7). |
| NFR-3 | Performance | Indicator pages and charts load in under 2 s locally. |
| NFR-4 | Accessibility | WCAG 2.2 AA as the aim. Every chart has a table and a text alternative. |
| NFR-5 | Browsers | The latest two versions of Chrome, Edge, Firefox and Safari. Desktop first, readable on mobile. |
| NFR-6 | Security | No secrets in the client. The OpenRouter key is used only on the server. |
| NFR-7 | Cost | Runs locally at no cost, apart from LLM usage. LLM budget: US$10 to start, as a limit on the OpenRouter key. |

---

## 7. API outline 🟡

Indicative only. The final contract is the FastAPI OpenAPI schema.

| Method | Path | Purpose |
|---|---|---|
| GET | `/themes` | List themes |
| GET | `/indicators?theme=&q=` | List or search indicators |
| GET | `/indicators/{id}` | Indicator detail, metadata and guidance |
| GET | `/series/{id}/observations?from=&to=&transform=` | Observations for a series |
| GET | `/series/{id}/observations.csv` | CSV download with metadata header |
| GET | `/comparisons` · `/comparisons/{id}` | Predefined comparisons and their data |
| GET | `/series` | List every series with its type, for filtering |
| GET | `/compare` · `/compare/observations` · `/compare/export.xlsx` (`?series=` two or more times) | Compare chosen series and export to Excel |
| POST | `/briefs` | Create a brief from an indicator and view state |
| POST | `/briefs/from-comparison` | Create a brief from a predefined comparison or chosen series |
| POST · DELETE | `/briefs/{id}/series` · `/briefs/{id}/series/{series_id}?transform=` | Add or remove a series |
| GET | `/briefs` | List saved briefs |
| GET · PATCH · DELETE | `/briefs/{id}` | Open, edit or delete a brief |
| POST | `/briefs/{id}/draft` | Draft "What the data shows" (AI-1) |
| GET | `/briefs/{id}/export.zip` | Markdown with its charts and data |
| GET | `/series/{id}/chart.{png\|svg}` · `/comparisons/{id}/chart.{png\|svg}` · `/compare/chart.{png\|svg}` | Export a chart (`?part=2` for the second of several) |

---

## 8. Pilot acceptance (validation by the creator)

The pilot is complete when the creator has done all of the following:

- [ ] Ingested 20–30 indicators, with spot checks passing (NFR-1).
- [ ] Completed the main user journey (PLAN.md §10) end to end.
- [ ] Used EconBrief for 3–5 real research questions and logged the time taken and friction points against their previous workflow.
- [ ] Produced at least one brief per theme, each exported to both Markdown and PDF.
- [ ] Kept a log of data and guidance errors found and fixed.
- [ ] Recorded a go / iterate / stop decision for the product phase.

---

## 9. Open items

| # | Item | Decide by |
|---|---|---|
| S1 | ~~Final indicator list and series IDs~~: decided, see Data_catalogue.md | — |
| S2 | ~~Confirm the predefined comparisons~~: decided, see 5.3.1 | — |
| S3 | ~~Brief storage, save and reopen~~: decided 25 December 2026, in the local database | — |
| S4 | ~~Freshness target~~: decided, ≤ 1 business day | — |
| S5 | ~~LLM budget (NFR-7)~~: decided 25 December 2026, US$10 to start | — |
| S6 | ~~LLM client library and default model~~: decided 25 December 2026, OpenAI SDK and GPT-6.2 Sol (Tech_stack.md §5) | — |
