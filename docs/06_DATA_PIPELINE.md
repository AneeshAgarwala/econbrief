# 06 — Data Sources & Ingestion Pipeline

Related: [04 Database](04_DATABASE.md) · [05 API](05_API.md) · [07 AI/RAG](07_AI_RAG.md) · [ADR-0005](adr/0005-observation-storage-model.md)

> Status tags are defined in [00_OVERVIEW](00_OVERVIEW.md#status-legend).

## 1. Summary

| Stage | Component | Status |
|---|---|---|
| Fetch | `services/abs_client.py: fetch_abs_data` | `IMPLEMENTED` |
| Transform | `services/abs_transformer.py: transform_abs_response` | `IMPLEMENTED · UNCOMMITTED`; not called by any endpoint or script |
| Map to indicators | none | `PLANNED` |
| Persist (upsert observations) | none | `PLANNED` |
| Run tracking | `IngestionRun` model only | `PLANNED` |
| Scheduling | none | `PLANNED` / `PROPOSED` |

**The pipeline is not wired end to end.** No code writes to `observations` or `ingestion_runs`.

## 2. Data sources

### 2.1 Australian Bureau of Statistics (ABS): `IMPLEMENTED` (fetch only)
- **API:** ABS Data API, an SDMX REST service. Base URL `https://data.api.abs.gov.au/rest` (hard-coded in `abs_client.py`).
- **Request shape:** `GET /data/{dataflow}/{data_key}?startPeriod=..&endPeriod=..&format=jsondata` with header `Accept: application/vnd.sdmx.data+json`.
- **Response format:** SDMX-JSON (`data.dataSets[]`, `data.structure.dimensions.{series,observation}`).
- **Authentication:** none is sent by the client.
- **Worked example in the repo:** dataflow `ABS,RES_DWELL`, key `1.1+1GSYD+1RNSW.Q`, periods `2020-Q1`…`2020-Q2` (`scripts/inspect_abs_response.py`). Confirmed against the live API on 2026-12-15 (one read-only request through `fetch_abs_data`; the script itself was not run):
  - Dataflow name: *Residential Dwellings: Unstratified Medians and Transfer Counts by Dwelling Type, GCCSA and Rest of State*.
  - Series dimensions: `MEASURE` (`1` = **Number of Established House Transfers**), `REGION` (`1GSYD` Greater Sydney, `1RNSW` Rest of NSW), `FREQ` (`Q` Quarterly). The key also asks for region code `1`, but the response contained only the two regions above.
  - Series keys `0:0:0` (Greater Sydney) and `0:1:0` (Rest of NSW). 2020-Q1/Q2 values 10009/9532 and 10137/9623 match the test fixture exactly.
  - Attributes present but **ignored by the transformer:** series `UNIT_MEASURE`, `UNIT_MULT`; observation `OBS_STATUS`, `OBS_COMMENT`. The response also has top-level `meta` and `errors` keys.
- **Rate limits, terms of use, and which dataflows matter:** `UNKNOWN` (Q3). Check the ABS documentation before scheduling bulk pulls.

### 2.2 Registered sources
`data_sources` is a registry, populated through `POST /api/v1/sources/` ([05](05_API.md)). No seed data ships with the repository. **The client does not read this table**; its base URL is a constant ([KI-007](14_KNOWN_ISSUES.md#ki-007)).

### 2.3 Future sources: `PLANNED`
More providers are intended ([ADR-0003](adr/0003-separate-service-and-api-layers.md)). Which ones is `UNKNOWN` (Q3).

## 3. Fetch: `abs_client.fetch_abs_data`

```mermaid
flowchart TD
    A[fetch_abs_data] --> B["httpx.get(url, params, headers, timeout=20)"]
    B -->|TimeoutException| T[raise ABSAPITimeoutError]
    B --> C[raise_for_status]
    C -->|HTTPStatusError| E1["raise ABSAPIError('returned HTTP status')"]
    B -->|RequestError| E2["raise ABSAPIError('Could not connect')"]
    C --> D["response.json()"]
    D -->|ValueError| E3["raise ABSAPIError('invalid JSON')"]
    D --> OK[return dict]
```

`ABSAPITimeoutError` subclasses `ABSAPIError`, so callers can catch either. There are no retries, no backoff and no caching ([KI-016](14_KNOWN_ISSUES.md#ki-016)).

## 4. Transform: `abs_transformer.transform_abs_response`

Status: `IMPLEMENTED · UNCOMMITTED`.

Input: the full SDMX-JSON dict. Output: `list[dict]`, one record per observation.

**Algorithm (as written):**
1. Take `data.dataSets[0]`. Raise `ValueError` if there are none. Further datasets are ignored.
2. Require exactly one observation dimension, with id `TIME_PERIOD` (otherwise `ValueError`).
3. For each series key (e.g. `"0:1:0"`), split on `:` and resolve each index through `structure.dimensions.series[*].values` using `keyPosition`. Raise `ValueError` on an out-of-range or non-integer index. A key with fewer parts than there are dimensions raises an unchecked `IndexError` (verified).
4. **Read the `MEASURE`, `REGION` and `FREQ` dimensions by name.** If any is missing, this raises `KeyError` (verified) ([KI-006](14_KNOWN_ISSUES.md#ki-006)).
5. For each observation, map the time index to its `TIME_PERIOD` id. Convert `observation[0]` to `Decimal(str(v))`, or `None` if null.

**Output record:**

| Field | Example | Present in DB? |
|---|---|---|
| `measure_code` / `measure_name` | `1` / `Number of Established House Transfers` | Intended for `indicators.code`/`name` (not wired) |
| `geography_code` | `1GSYD` | **No column** |
| `geography` | `Greater Sydney` | `observations.geography` |
| `frequency_code` | `Q` | Intended for `indicators.frequency` (not wired) |
| `series_key` | `0:0:0` | `observations.series_key` |
| `period` | `2020-Q1` | `observations.period` |
| `value` | `Decimal('10009')` or `None` | `observations.value` (**NOT NULL**, [KI-005](14_KNOWN_ISSUES.md#ki-005)) |
| `status` | always `None` (`OBS_STATUS` is ignored) | `observations.status` |
| *(not emitted)* | `UNIT_MEASURE`, `UNIT_MULT` | `indicators.unit` is NOT NULL but has no source; the scale multiplier is lost ([ADR-0007](adr/0007-observation-identity-and-provenance.md)) |

Test coverage: one happy-path test (`tests/unit/test_abs_transformer.py`). Error paths are untested ([11](11_TESTING.md)).

## 5. Planned ingestion pipeline

The models and the transformer show the intent: fetch → transform → persist, with run tracking. The **flow below is `PROPOSED`**. Implemented parts are solid boxes; the rest is dashed.

```mermaid
flowchart LR
    TRG["Trigger<br/>(CLI / API / scheduler)<br/>PROPOSED"]:::planned --> RUN["Create ingestion_runs row<br/>status=running<br/>PLANNED"]:::planned
    RUN --> F["fetch_abs_data<br/>IMPLEMENTED"]:::done
    F --> T["transform_abs_response<br/>IMPLEMENTED, UNCOMMITTED"]:::done
    T --> MAP["Upsert indicator<br/>(source_id, measure_code)<br/>PLANNED"]:::planned
    MAP --> UP["Upsert observations<br/>ON CONFLICT on a stable series identity<br/>(see ADR-0007, Proposed)<br/>PLANNED"]:::planned
    UP --> FIN["Update run: status, completed_at,<br/>records_processed<br/>PLANNED"]:::planned
    F -. error .-> FAIL["Mark run failed<br/>PLANNED"]:::planned
    T -. error .-> FAIL
    classDef done fill:#d4edda,stroke:#2e7d32;
    classDef planned fill:#fff,stroke:#888,stroke-dasharray:4 3;
```

**Prerequisites before implementing** (all are in [14_KNOWN_ISSUES](14_KNOWN_ISSUES.md)):
1. Decide null-value handling (KI-005).
2. Generalise the transformer beyond `MEASURE/REGION/FREQ` and use stable, code-based series keys (KI-006).
3. Add indicator uniqueness that includes the dataflow, plus lineage columns (KI-009, [ADR-0007](adr/0007-observation-identity-and-provenance.md) Proposed).
4. Introduce migrations (KI-008).
5. Use the `data_sources` row for the base URL, or remove the column (KI-007).

**Scheduling options (`PROPOSED`):** start with a CLI script (`python -m scripts.ingest ...`). Move to cron or a cloud scheduler once deployed ([13](13_DEPLOYMENT.md)). Consider APScheduler or a task queue only if needed.
