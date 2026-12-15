# 06 — Data Sources & Ingestion Pipeline

Related: [04 Database](04_DATABASE.md) · [05 API](05_API.md) · [07 AI/RAG](07_AI_RAG.md) · [ADR-0005](adr/0005-observation-storage-model.md)

> Status tags are defined in [00_OVERVIEW](00_OVERVIEW.md#status-legend).

## 1. Summary

| Stage | Component | Status |
|---|---|---|
| Fetch | `services/abs_client.py: fetch_abs_data` | `IMPLEMENTED` |
| Transform | `services/abs_transformer.py: transform_abs_response` | `IMPLEMENTED · COMMITTED` (`df201b0`); 2026-12-15 hardening in `c43d026`; not called by any endpoint or script |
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

Status: `IMPLEMENTED · COMMITTED` (`df201b0`). The defensive hardening described here was added in `c43d026` (2026-12-15). Not called by any endpoint or script.

Input: the full SDMX-JSON dict. Output: `list[dict]`, one record per observation.

**Algorithm (as written, with the hardening):**
1. Take `data.dataSets[0]`. Raise `ValueError` if there are none. Further datasets are ignored.
2. Require exactly one observation dimension, with id `TIME_PERIOD` (otherwise `ValueError`).
3. Resolve **dataset-level** attributes (`structure.attributes.dataSet`, indexes in `dataSets[0].attributes`).
4. For each series key (e.g. `"0:1:0"`), require exactly one non-negative integer part per series dimension (otherwise `ValueError`), then resolve each index through `structure.dimensions.series[*].values` using `keyPosition` (out of range → `ValueError`).
5. Keep **every** series dimension in `dimensions`. Fill the `MEASURE`, `REGION` and `FREQ` convenience fields when those dimensions exist; otherwise they are `None` (previously `KeyError`).
6. Resolve **series-level** attributes from `series[key].attributes`.
7. For each observation, map the time index to its `TIME_PERIOD` id (out of range → `ValueError`). Convert `observation[0]` to `Decimal(str(v))`, or keep `None` for a null value (null observations are retained; persistence policy is undecided, [KI-005](14_KNOWN_ISSUES.md#ki-005)). Resolve **observation-level** attributes from `observation[1:]`.

An attribute index that is `null` or absent means "not set" (`None`). An index outside the declared values raises `ValueError`. The three attribute levels are merged into one `attributes` dict per record.

**Output record:**

| Field | Example | Present in DB? |
|---|---|---|
| `measure_code` / `measure_name` | `1` / `Number of Established House Transfers`; `None` without `MEASURE` | Intended for `indicators.code`/`name` (not wired) |
| `geography_code` | `1GSYD`; `None` without `REGION` | **No column** |
| `geography` | `Greater Sydney`; `None` without `REGION` | `observations.geography` (NOT NULL) |
| `frequency_code` | `Q` | Intended for `indicators.frequency` (not wired) |
| `dimensions` | `{"MEASURE": {"code": "1", "name": "…"}, "REGION": {…}, "FREQ": {…}}`, all series dimensions in key order | **No column** ([ADR-0007](adr/0007-observation-identity-and-provenance.md) proposes one; Proposed) |
| `series_key` | `0:0:0`, **unchanged**: positional and response-relative | `observations.series_key` (unsafe as an identity, [KI-006](14_KNOWN_ISSUES.md#ki-006)) |
| `period` | `2020-Q1` | `observations.period` |
| `value` | `Decimal('10009')` or `None` | `observations.value` (**NOT NULL**, [KI-005](14_KNOWN_ISSUES.md#ki-005)) |
| `status` | `OBS_STATUS` code, e.g. `q` ("not available"), or `None` | `observations.status` |
| `unit_measure` | `NUM`, `AUD`, `IN` | Intended for `indicators.unit` (not wired) |
| `unit_mult` | `"0"`, `"3"`, `"6"` (the code; **not applied** to `value`) | **No column** |
| `obs_comment` | `None` in every tested response | **No column** |
| `attributes` | `{id: {"code", "name"} or None}` for every declared attribute at any level, e.g. `BASE_PERIOD`, `DECIMALS` | **No column** |

**Tested scope.** Real responses from five ABS requests, saved on 2026-12-15 ([`tests/fixtures/abs/`](../tests/fixtures/abs/README.md)): `RES_DWELL` (two requests), `CPI`, `BOP` (no `REGION`; null values with `OBS_STATUS`) and `JV` (`UNIT_MULT = 3`). Not tested: other SDMX providers, multiple datasets, attribute values without an `id`. Compatibility beyond these ABS dataflows is **not established**.

Test coverage: `tests/unit/test_abs_transformer.py` (inline fixture) and `tests/unit/test_abs_transformer_fixtures.py` (real fixtures plus error paths) ([11](11_TESTING.md)).

## 5. Planned ingestion pipeline

The models and the transformer show the intent: fetch → transform → persist, with run tracking. The **flow below is `PROPOSED`**. Implemented parts are solid boxes; the rest is dashed.

```mermaid
flowchart LR
    TRG["Trigger<br/>(CLI / API / scheduler)<br/>PROPOSED"]:::planned --> RUN["Create ingestion_runs row<br/>status=running<br/>PLANNED"]:::planned
    RUN --> F["fetch_abs_data<br/>IMPLEMENTED"]:::done
    F --> T["transform_abs_response<br/>IMPLEMENTED"]:::done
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
