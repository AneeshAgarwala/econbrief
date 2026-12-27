# EconBrief — Architecture

**Version:** 0.1 (pilot) · **Last updated:** 25 December 2026
**Related:** [Tech_stack.md](Tech_stack.md) · [Spec.md](Spec.md) · [Data_catalogue.md](Data_catalogue.md) · [Code_standards.md](Code_standards.md)

This document follows the choices in Tech_stack.md. Where those are 🟡 proposed or ⬜ open, the matching part here is marked the same way.

---

## 1. System context

```mermaid
flowchart LR
    U[User / researcher] -->|browser| FE[Next.js frontend]
    FE -->|REST / JSON| API[FastAPI backend]
    API --> DB[(SQLite)]
    API -->|factual drafting| OR[OpenRouter LLM]
    ING[Ingestion jobs] --> DB
    ING -->|SDMX| ABS[ABS Data API]
    ING -->|CSV / XLSX| RBA[RBA statistical tables]
    CRON[Manual command, run by the creator] --> ING
```

---

## 2. Components

| Component | Responsibility | Location |
|---|---|---|
| **Frontend** | Catalogue, search, indicator pages, charts, comparisons, brief editor, export buttons | `frontend/` |
| **API layer** | HTTP routing, request validation, response schemas. No business logic. | `backend/app/api/` |
| **Schemas** | Pydantic models that define the API contract | `backend/app/schemas/` |
| **Services** | Business logic (see 2.1) | `backend/app/services/` |
| **Models** | SQLAlchemy ORM models | `backend/app/models/` |
| **Ingestion CLI** | Fetch → parse → validate → store, one source at a time | `backend/app/services/ingest/` + CLI entry point |
| **Database** | Series, observations, metadata, briefs, run logs | SQLite (`data/econbrief.db`) |

### 2.1 Service modules

| Module | Responsibility |
|---|---|
| `ingest/abs.py`, `ingest/rba.py` | Source-specific URLs and parsing |
| `ingest/fetch.py`, `ingest/store.py`, `ingest/runner.py` | HTTP with retries, release-based storage, run orchestration |
| `catalogue_data.py`, `catalogue_sync.py` | Verified series definitions, synced into the database |
| `ingest/validate.py` | Checks run at ingestion (unit, frequency, range, duplicates, gaps) |
| `catalogue.py` | Themes, indicators, search |
| `observations.py` | Reading series data, choosing the release, filtering by date |
| `transforms.py` | Level, % change on previous period, % change on a year earlier |
| `comparisons.py` | Predefined comparisons and compatibility rules |
| `series_types.py`, `custom_comparisons.py` | Series types, and comparisons of series the user chooses |
| `workbook.py` | Excel export of a comparison of chosen series |
| `guidance_data.py`, `guidance.py` | Curated guidance, known breaks and official references |
| `periods.py` | Period labels and arithmetic |
| `charts.py` | Builds Vega-Lite specs ✅ shared by the frontend and exports |
| `brief_text.py` | The text filled in for a brief, from stored values and guidance |
| `briefs.py` | Creating, saving, editing and laying out briefs, and the Markdown export |
| `chart_export.py` | Rendering a chart spec as PNG or SVG |
| `llm/client.py`, `llm/drafting.py`, `llm/validator.py`, `llm/prompts/` | Factual drafting and deterministic claim checking |

---

## 3. Data model

```mermaid
erDiagram
    SOURCE ||--o{ SERIES : publishes
    THEME ||--o{ INDICATOR : groups
    INDICATOR ||--o{ SERIES : "has versions"
    INDICATOR ||--|| GUIDANCE : "described by"
    SERIES ||--o{ OBSERVATION : contains
    RELEASE ||--o{ OBSERVATION : "delivered in"
    SERIES ||--o{ RELEASE : has
    INGESTION_RUN ||--o{ RELEASE : creates
    COMPARISON }o--o{ SERIES : pairs
    INDICATOR ||--o{ BRIEF : "subject of"
    BRIEF ||--o{ LLM_DRAFT : has

    SOURCE { string id PK; string name; string base_url; string licence; string attribution }
    THEME { string id PK; string name; int sort_order }
    INDICATOR { string id PK; string theme_id FK; string name; string description }
    GUIDANCE { string indicator_id PK "defined in code, not a table"; text definition; text release_timing; text data_origin; text context; json breaks; json references; date reviewed_on }
    SERIES { string id PK; string indicator_id FK; string source_id FK; string source_key; string unit; string frequency; string seasonal_adjustment; datetime last_checked_at }
    RELEASE { string id PK; string series_id FK; datetime retrieved_at; string release_tag; string run_id FK }
    OBSERVATION { string series_id FK; date period_start; numeric value; string release_id FK }
    INGESTION_RUN { string id PK; string source_id; datetime started_at; string status; int rows_added; int rows_revised; text errors }
    COMPARISON { string id PK "defined in code, not a table"; string name; text context_note }
    BRIEF { string id PK; string indicator_id FK; string title; json snapshot; json texts; datetime created_at; datetime updated_at }
    LLM_DRAFT { string id PK; string brief_id FK; string model_id; string prompt_version; string input_hash; json claims; string text; float cost_usd; datetime accepted_at }
```

**Key rules:**

- `OBSERVATION` is unique on (`series_id`, `period_start`, `release_id`). A revision is a new row under a new release and never an update in place.
- The "current" value of a period is the one from its latest release.
- A null `value` records that the source withdrew the period in that release. The period then has no current value, and its earlier values are kept.
- `SERIES.last_checked_at` is when the source was last read successfully, whether or not anything changed. `RELEASE.retrieved_at` is when something last changed.
- `value` is stored as an exact decimal (decimal text in SQLite, via a SQLAlchemy type). `period_start` together with the series' `frequency` defines the period.
- `BRIEF.snapshot` holds the figures, chart and generated text as they were when the brief was created, and which series, charts and tables it has and where they go. The figures of a series are never updated, so a revision cannot change a brief. `BRIEF.texts` holds only what the user wrote or changed. Fields added to the snapshot's schema need defaults, so that saved briefs still open.

---

## 4. Main flows

### 4.1 Ingestion

```mermaid
sequenceDiagram
    participant C as Creator (manual command)
    participant I as Ingestion CLI
    participant S as Source (ABS/RBA)
    participant V as Validator
    participant D as Database
    C->>I: run --source abs|rba
    I->>D: create INGESTION_RUN
    loop each series in catalogue
        I->>S: fetch (httpx, timeout, retry)
        S-->>I: SDMX-CSV / CSV / XLSX
        I->>I: parse into a normalised frame
        I->>V: validate (unit, freq, range, dupes, gaps)
        alt valid and changed
            I->>D: insert RELEASE + new/revised OBSERVATIONs
        else valid and unchanged
            I->>D: nothing written
        else invalid
            I->>D: log error and keep previous release
        end
    end
    I->>D: close INGESTION_RUN (status, counts)
```

- Each series is stored before the next is fetched. A malformed file or unexpected error fails only its own series, and an interrupted run is closed as failed.
- If more than 4 stored periods are missing from the source, nothing is stored for that series: that is more likely a broken file than a revision.
- Revisions of more than 1 percentage point, or 5% of an index or level, are stored and reported as warnings.

### 4.2 Exploring and comparing

1. The frontend requests `/indicators/{id}` (metadata and guidance) and `/series/{id}/observations`. Guidance is defined in code (`guidance_data.py`) and not stored in the database, for the same reasons as comparisons. A block with no `reviewed_on` date is returned with `awaiting_review: true`.
2. The backend applies the requested transformation in `transforms.py` and returns the data plus a Vega-Lite spec ✅ (confirmed 21 December 2026). The frontend only renders the spec with `react-vega`. Today: `GET /series/{id}/observations?start&end&transform` and `GET /series/{id}/observations.csv` with the same parameters. `transform` is `level` (default), `pct_change_previous` or `pct_change_year`; each series lists the ones it offers (Spec.md EXPL-5 rules).
3. For a comparison, `comparisons.py` checks compatibility, decides how units are handled (convert to % change, or dual axis with a warning) and returns both series at their native frequencies. Today: `GET /comparisons?indicator`, `GET /comparisons/{id}` (views, units, shared period, warnings) and `GET /comparisons/{id}/observations?view&start&end` (each series' rows, the charts and the combined tables). Comparisons are defined in code (`comparisons_data.py`) and are not stored in the database: they are curated and read-only, and nothing queries them by SQL. Each comparison has one or more views, each listing its series, their transformations and whether they share an axis. Each comparison also has a context note and references (COMP-4).
4. For series the user chooses (COMP-5), `GET /series` lists every series with its type, and `GET /compare`, `GET /compare/observations` and `GET /compare/export.xlsx` take `series` two or more times. `charts.comparison_charts` splits more than four lines over several charts with the same axes, and `tables.combined_tables` builds one table for each frequency. `custom_comparisons.py` checks the selection, builds the views and reuses the same code as predefined comparisons. An incompatible selection returns 422 with the reason. Nothing is stored: the selection lives in the page URL.

### 4.3 AI factual drafting

```mermaid
sequenceDiagram
    participant U as User
    participant A as API
    participant L as OpenRouter LLM
    participant V as Claim validator
    participant D as Database
    U->>A: POST /briefs/{id}/draft
    A->>D: load the figures saved in the brief
    A->>L: prompt (versioned) + data only → structured claims
    L-->>A: [{text, figures}]
    A->>V: check each claim against those figures
    V-->>A: pass / fail per claim
    A->>D: store LLM_DRAFT (model, prompt version, input hash, results)
    A-->>U: validated claims only, labelled "AI-drafted"
```

`llm/client.py` makes the call with the OpenAI SDK, and holds all LLM network access. The brief's section keeps its "drafted automatically" label while its text equals the latest `LLM_DRAFT` and `accepted_at` is empty, so any edit removes it. Drafting never replaces text the user wrote or accepted (409). `compare_models.py` compares models on the same task.

A brief with one series uses the prompt `draft_v1`. With several, it uses `draft_series_v1`, in which every figure also names its series. The validator then splits a sentence at the series' names and checks each part against that series alone (`check_series_draft`).

### 4.4 Brief export

`brief_text.py` writes the generated sections for one series, `brief_parts.py` combines the series of a brief into charts, tables and sections, and `briefs.py` saves and exports the result. A brief is stored as one JSON snapshot. Series added later are in its `added` list, so briefs saved before that existed still open. Its `layout` list holds the charts and tables the user has moved, by ID (`chart-0`, `table-Q`), and is empty until then. The page (`brief-layout.ts`) and the Markdown export (`brief_parts.place`) split text into paragraphs the same way, so change them together:

- Markdown: `briefs.to_markdown`, downloaded as a zip with the charts and one CSV for each series.
- PDF: the brief page's print stylesheet, through the browser's "Save as PDF".
- PNG/SVG: `vl-convert-python`, with no network access.
- CSV: observations plus a metadata header.

---

## 5. Deployment

**Pilot: local only ✅.** Production hosting is deferred (Tech_stack.md T4).

```mermaid
flowchart LR
    subgraph "Local machine"
        FE[Next.js dev server] --> API[FastAPI / uvicorn] --> DB[(SQLite file)]
        ING[Ingestion CLI] --> DB
    end
    subgraph GitHub
        CI[Actions: CI]
    end
    API --> OR[OpenRouter]
```

| Environment | Database | Notes |
|---|---|---|
| Local | SQLite at `data/econbrief.db` | Created by migrations. Tests use a temporary database built from saved fixtures. |
| CI | Temporary SQLite | No network access to ABS or RBA in tests |
| Production | ⬜ Deferred | Moving to a hosted database is a `DATABASE_URL` change plus a data migration |

## 6. Cross-cutting concerns

| Concern | Approach |
|---|---|
| Configuration | pydantic-settings. Keys are listed in `.env.example`. |
| Secrets | Environment variables only. The OpenRouter key is used only on the server. |
| Logging | Structured logs. Ingestion runs are stored in `INGESTION_RUN`. |
| Errors | Consistent error format from the API. The frontend shows specific, honest messages (Brand.md §5). |
| Caching | TanStack Query on the client ✅. Data responses carry `Cache-Control: private, max-age=60` ✅. |
| Attribution | Source and retrieval date travel with every response and export. |

---

## 7. Open architectural items

| # | Item | Links |
|---|---|---|
| A1 | Brief storage model (server, client or export-only) | Tech_stack.md T5, Spec.md BRIEF-6 |
| A2 | ~~LLM client library and default model~~: decided, OpenAI SDK and GPT-6.2 Sol | Tech_stack.md T1, T2 |
| A3 | Production hosting | Tech_stack.md T4 |
| A5 | ~~Daily vs monthly RBA series~~: decided, monthly tables (F1.1, F2.1) are used | Data_catalogue.md §2 |
