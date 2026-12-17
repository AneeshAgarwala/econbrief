# EconBrief — Architecture

**Version:** 0.1 (pilot) · **Last updated:** 17 December 2026
**Related:** [Tech_stack.md](Tech_stack.md) · [Spec.md](Spec.md) · [Data_catalogue.md](Data_catalogue.md) · [Code_standards.md](Code_standards.md)

This document follows the choices in Tech_stack.md. Where those are 🟡 proposed or ⬜ open, the matching part here is marked the same way.

---

## 1. System context

```mermaid
flowchart LR
    U[User / researcher] -->|browser| FE[Next.js frontend]
    FE -->|REST / JSON| API[FastAPI backend]
    API --> DB[(PostgreSQL)]
    API -->|factual drafting| OR[OpenRouter LLM]
    ING[Ingestion jobs] --> DB
    ING -->|SDMX| ABS[ABS Data API]
    ING -->|CSV / XLSX| RBA[RBA statistical tables]
    CRON[GitHub Actions cron 🟡] --> ING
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
| **Database** | Series, observations, metadata, guidance, briefs, run logs | PostgreSQL |

### 2.1 Service modules

| Module | Responsibility |
|---|---|
| `ingest/abs.py`, `ingest/rba.py` | Source-specific fetching and parsing |
| `ingest/validate.py` | Checks run at ingestion (unit, frequency, range, duplicates, gaps) |
| `catalogue.py` | Themes, indicators, search |
| `observations.py` | Reading series data, choosing the release, filtering by date |
| `transforms.py` | Level, % change on previous period, % change on a year earlier |
| `comparisons.py` | Predefined comparisons and compatibility rules |
| `charts.py` | Builds Vega-Lite specs 🟡 shared by the frontend and exports |
| `briefs.py` | Assembling and editing briefs |
| `export.py` | Rendering Markdown, PDF, PNG/SVG and CSV |
| `llm/drafting.py`, `llm/validator.py`, `llm/prompts/` | Factual drafting and deterministic claim checking |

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
    GUIDANCE { string indicator_id PK; text definition; text context_paragraph; text limitations; json known_breaks; json references }
    SERIES { string id PK; string indicator_id FK; string source_id FK; string source_key; string unit; string frequency; string seasonal_adjustment }
    RELEASE { string id PK; string series_id FK; datetime retrieved_at; string release_tag; string run_id FK }
    OBSERVATION { string series_id FK; date period_start; numeric value; string release_id FK }
    INGESTION_RUN { string id PK; string source_id; datetime started_at; string status; int rows_added; int rows_revised; text errors }
    COMPARISON { string id PK; string name; text context_note }
    BRIEF { string id PK; string indicator_id FK; json view_state; json sections; datetime created_at }
    LLM_DRAFT { string id PK; string brief_id FK; string model_id; string prompt_version; string input_hash; json claims; string validation_status }
```

**Key rules:**

- `OBSERVATION` is unique on (`series_id`, `period_start`, `release_id`). A revision is a new row under a new release and never an update in place.
- The "current" value is the observation from the series' latest successful release.
- `value` is stored as `NUMERIC`. `period_start` together with the series' `frequency` defines the period.
- How `BRIEF` is stored depends on Tech_stack.md T5 ⬜. If briefs are not stored on the server, the table is dropped and briefs exist only on the client.

---

## 4. Main flows

### 4.1 Ingestion

```mermaid
sequenceDiagram
    participant C as Cron (GitHub Actions)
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

### 4.2 Exploring and comparing

1. The frontend requests `/indicators/{id}` (metadata and guidance) and `/series/{id}/observations`.
2. The backend applies the requested transformation in `transforms.py` and returns the data plus a Vega-Lite spec 🟡.
3. For a comparison, `comparisons.py` checks compatibility, decides how units are handled (convert to % change, or dual axis with a warning) and returns both series at their native frequencies.

### 4.3 AI factual drafting

```mermaid
sequenceDiagram
    participant U as User
    participant A as API
    participant L as OpenRouter LLM
    participant V as Claim validator
    participant D as Database
    U->>A: POST /briefs/{id}/draft-facts
    A->>D: load observations + metadata for brief
    A->>L: prompt (versioned) + data only → structured claims
    L-->>A: [{text, observation_ids, values}]
    A->>V: check each value against DB (within published precision)
    V-->>A: pass / fail per claim
    A->>D: store LLM_DRAFT (model, prompt version, input hash, results)
    A-->>U: validated claims only, labelled "AI-drafted"
```

The client library (LangChain or the OpenAI SDK) and the default model are ⬜ open (Tech_stack.md T1, T2). The flow above is the same either way.

### 4.4 Brief export

`briefs.py` assembles the sections, `charts.py` produces the specs, and `export.py` renders them:

- Markdown: Jinja2 template.
- PDF: Jinja2 HTML template → WeasyPrint.
- PNG/SVG: `vl-convert-python`.
- CSV: observations plus a metadata header.

---

## 5. Deployment

```mermaid
flowchart LR
    subgraph Vercel 🟡
        FE[Next.js]
    end
    subgraph "Backend host ⬜ (Render / Fly / Railway)"
        API[FastAPI]
    end
    subgraph "Managed Postgres ⬜ (Neon / Supabase)"
        DB[(PostgreSQL)]
    end
    subgraph GitHub
        CI[Actions: CI]
        CRON[Actions: scheduled ingestion]
    end
    FE --> API --> DB
    CRON --> DB
    API --> OR[OpenRouter]
```

| Environment | Database | Notes |
|---|---|---|
| Local | Postgres in Docker Compose 🟡 | Seeded from saved fixtures, so no network is needed |
| Production | Managed Postgres, free tier | Migrations run with Alembic at deploy time |

---

## 6. Cross-cutting concerns

| Concern | Approach |
|---|---|
| Configuration | pydantic-settings. Keys are listed in `.env.example`. |
| Secrets | Environment variables only. The OpenRouter key is used only on the server. |
| Logging | Structured logs. Ingestion runs are stored in `INGESTION_RUN`. |
| Errors | Consistent error format from the API. The frontend shows specific, honest messages (Brand.md §5). |
| Caching | TanStack Query on the client 🟡. HTTP caching headers on observation endpoints. |
| Cold starts | The free-tier backend may sleep, so the frontend shows a loading state. |
| Attribution | Source and retrieval date travel with every response and export. |

---

## 7. Open architectural items

| # | Item | Links |
|---|---|---|
| A1 | Brief storage model (server, client or export-only) | Tech_stack.md T5, Spec.md BRIEF-6 |
| A2 | LLM client library and default model | Tech_stack.md T1, T2 |
| A3 | Hosting providers | Tech_stack.md T3, T4 |
| A4 | Confirm Vega-Lite as the shared chart format | Tech_stack.md §3.1 |
| A5 | Whether daily RBA series are stored daily or reduced to monthly (end-of-month or average) | Data_catalogue.md §3.4 |
