# 07 — AI / RAG Architecture (Planned)

Related: [01 Product vision](01_PRODUCT_VISION.md) · [04 Database](04_DATABASE.md) · [06 Data pipeline](06_DATA_PIPELINE.md) · [08 Roadmap](08_ROADMAP.md)

> **Nothing in this document is implemented.** The repository contains no LLM, embedding, vector-store or prompt code, and no AI dependencies are listed in `requirements.txt`. The intent to build AI-generated briefs comes from the owner's documentation brief (2026-12-13) and the product name. Everything below is `PROPOSED` unless it is marked `UNKNOWN`.

## 1. What exists today that AI would build on

| Asset | Status | Relevance |
|---|---|---|
| Structured observations table (`NUMERIC` values, period, geography) | Schema `IMPLEMENTED`, **no data loaded** | The ground truth that briefs must cite |
| ABS client + transformer | `IMPLEMENTED · COMMITTED` (transformer hardening in `c43d026`) | Supplies the data. Traceability of figures depends on [ADR-0007](adr/0007-observation-identity-and-provenance.md) (Proposed) |
| PostgreSQL | `IMPLEMENTED` | Could host vectors via `pgvector` (extension availability not checked) |

**Hard dependency:** briefs need data in the database. That means the ingestion pipeline ([06 §5](06_DATA_PIPELINE.md#5-planned-ingestion-pipeline)) has to come first.

## 2. Open decisions (`UNKNOWN`)

| # | Decision | Notes |
|---|---|---|
| Q2 | What a brief is: audience, length, structure, cadence | Drives prompt design and evaluation |
| Q5 | LLM provider and model | Not chosen. Cost ceiling and data-residency needs are unknown |
| Q5 | Embedding model and vector store | Not chosen |
| — | Unstructured corpus to retrieve from (ABS release commentary, methodology notes, other publications?) | Not identified |
| — | Human review before publication? | Not stated |

## 3. Proposed design principle: compute facts, then narrate

Economic statistics are numeric and structured. Retrieving numbers through vector similarity, and letting an LLM do arithmetic, are both common sources of factual error. **Proposal:** split the work into two parts:

1. **Deterministic fact layer.** SQL and Python compute changes, growth rates, comparisons and latest values from `observations`. Each fact carries the IDs of the observations it came from.
2. **Narrative layer.** An LLM receives *only* the computed facts, plus optional retrieved text context. It writes the brief and must cite fact IDs. It is instructed not to introduce numbers that are absent from the facts.
3. **Retrieval (the "RAG" part)** is used for **text**: methodology notes, release commentary, and definitions of indicators. It is not used for the numbers themselves.

```mermaid
flowchart TB
    subgraph Data["Existing / planned data layer"]
        OBS[("observations<br/>(schema IMPLEMENTED,<br/>empty)")]
        DOCS[("text corpus<br/>UNKNOWN source")]
    end
    REQ["Brief request<br/>(topic, indicators, period)"] --> PLAN["Query planner<br/>PROPOSED"]
    PLAN --> FACTS["Fact computation (SQL/Python)<br/>deterministic, PROPOSED"]
    FACTS --> OBS
    PLAN --> RET["Text retrieval<br/>(vector / hybrid search)<br/>PROPOSED"]
    RET --> VS[("Vector index<br/>pgvector or other<br/>UNKNOWN")]
    DOCS --> EMB["Chunk + embed<br/>PROPOSED"] --> VS
    FACTS --> GEN["LLM generation<br/>facts + context → brief with citations<br/>PROPOSED"]
    RET --> GEN
    GEN --> VAL["Validation<br/>every number must match a fact<br/>PROPOSED"]
    VAL -->|pass| OUT["Brief + citations"]
    VAL -->|fail| GEN
```

## 4. Component options (`PROPOSED`, for the owner to decide)

| Component | Option A | Option B | Considerations |
|---|---|---|---|
| Vector store | **pgvector** in the existing Postgres | Dedicated store (e.g. Qdrant, a managed vector DB) | A: one database, transactional, simpler ops. B: scales further, but adds a service |
| LLM | Hosted frontier model API | Self-hosted open model | Quality and tool use vs. cost, privacy, ops burden |
| Orchestration | Plain Python in `services/` | Framework (LangChain, LlamaIndex) | Plain code keeps [ADR-0003](adr/0003-separate-service-and-api-layers.md) layering clear and is easier to test |
| Retrieval | Dense vectors | Hybrid (BM25 + dense) | Statistical terminology often benefits from lexical matching |

The choice of each should be recorded as a new ADR ([adr/README](adr/README.md)).

## 5. Proposed code placement

Consistent with current layering ([03](03_ARCHITECTURE.md#3-layering-rules)):

```
backend/app/services/facts.py        # deterministic fact computation
backend/app/services/retrieval.py    # embedding + vector search
backend/app/services/briefs.py       # orchestration + LLM call + validation
backend/app/api/briefs.py            # POST /api/v1/briefs
backend/app/models/brief.py          # persisted briefs + citations (optional)
```

## 6. Evaluation and safety (`PROPOSED`)
- **Numeric faithfulness:** automatically check that every number in the output appears in, or can be derived from, the supplied facts.
- **Citation coverage:** every claim maps to a fact ID or a retrieved chunk.
- **Golden set:** a small set of brief requests with expected key facts, run in CI with the LLM mocked for unit tests. Live-model evaluations run separately.
- **Cost and latency logging** per request.
- **Prompt-injection hygiene:** treat retrieved text as data, never as instructions.

## 7. Preconditions checklist
- [ ] Ingestion pipeline persisting observations ([F-006](09_FEATURES.md#f-006-ingestion-pipeline-planned))
- [ ] Observation query API ([F-007](09_FEATURES.md#f-007-indicator--observation-query-api-planned))
- [ ] Answers to Q2 and Q5
- [ ] ADRs for LLM provider and vector store
