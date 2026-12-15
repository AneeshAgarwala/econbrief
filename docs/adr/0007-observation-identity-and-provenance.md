# ADR-0007: Observation identity, provenance and ingestion-run linkage

- **Status:** **Proposed.** Not accepted. Requires owner decisions (§8). Nothing here is implemented.
- **Date:** 2026-12-15
- **Provenance:** Drafted during a documentation review. It would revise parts of [ADR-0005](0005-observation-storage-model.md) if accepted.
- **Related:** [04 Database](../04_DATABASE.md) · [06 Data pipeline](../06_DATA_PIPELINE.md) · [03 §8 Data lifecycle](../03_ARCHITECTURE.md#8-data-lifecycle-from-external-source-to-research-brief) · [KI-005](../14_KNOWN_ISSUES.md#ki-005) · [KI-006](../14_KNOWN_ISSUES.md#ki-006) · [KI-009](../14_KNOWN_ISSUES.md#ki-009)

## 1. Problem

EconBrief's value depends on every stored number being (a) unambiguously identified, (b) stored once even when re-ingested, and (c) traceable to where and when it came from. The current schema can't guarantee any of the three, and the ingestion pipeline that would rely on it hasn't been written yet. That makes now the cheapest moment to decide.

## 2. Current design (`IMPLEMENTED · COMMITTED`, schema only; nothing writes observations)

- `indicators(id, source_id, code, name, unit NOT NULL, frequency NOT NULL)`: one row per *measure*. There is no dataflow/dataset column and no uniqueness on `(source_id, code)`.
- `observations(id, indicator_id, series_key, geography, period, value NOT NULL, status)` with `UNIQUE (indicator_id, series_key, period)`.
- `series_key` is the SDMX-JSON series key **as returned in one response**, e.g. `0:1:0`, as produced by `abs_transformer.py` (`COMMITTED`, `df201b0`; the later hardening deliberately leaves it unchanged).
- `ingestion_runs(id, source_id, started_at, completed_at, status, records_processed)`. Observations do **not** reference runs. No request parameters, raw payload or retrieval metadata are stored.

## 3. Evidence

These were observed against the live ABS API, `ABS,RES_DWELL`, on 2026-12-15.

1. **Positional keys are unstable.** SDMX-JSON series keys are indexes into the dimension values *present in that response*:

   | Request key | Rest of NSW, 2020-Q1 (value 10137) | Greater Sydney |
   |---|---|---|
   | `1.1GSYD+1RNSW.Q` | `series_key = 0:1:0` | `0:0:0` |
   | `1.1RNSW.Q` | `series_key = 0:0:0` | not requested |

   With the current unique key, ingesting the second request after the first would match **Greater Sydney's** row `(indicator, "0:0:0", 2020-Q1)`. An upsert would then **overwrite Greater Sydney's value with Rest of NSW's**. This is silent corruption, not merely duplication.
2. **Measure codes are not globally unique.** `MEASURE=1` means "Number of Established House Transfers" in `RES_DWELL`. Nothing prevents another dataflow from also using `1`, and `indicators` has no dataflow column to tell them apart.
3. **Units travel as attributes, not dimensions.** The response declares series attributes `UNIT_MEASURE` and `UNIT_MULT`, and observation attributes `OBS_STATUS` and `OBS_COMMENT`. The transformer as committed ignores all of them (the 2026-12-15 hardening in `c43d026` reports them, but the schema has nowhere to store the multiplier). So `indicators.unit` (NOT NULL) has no source, and a scaled value (e.g. in thousands) would be stored without its multiplier.
4. **Dimension sets differ by dataflow.** `RES_DWELL` uses `MEASURE`, `REGION` and `FREQ`. The transformer as committed hard-codes these three and raises `KeyError` otherwise (hardening: generic `dimensions`, `None` for absent ones). Other dataflows and other providers will use different dimensions (e.g. adjustment type), so the dimension *set* cannot be fixed in the schema.

## 4. Requirements the design must meet

| # | Requirement |
|---|---|
| R1 | **Stable identity:** the same real-world series gets the same key regardless of how it was requested. |
| R2 | **Provider-agnostic:** works for any SDMX dataflow and for non-SDMX providers. |
| R3 | **Queryable:** commonly filtered facets (geography, frequency) can be filtered without parsing strings. |
| R4 | **Complete meaning:** unit, unit multiplier, and adjustment (where present) are stored with the series. |
| R5 | **Provenance:** every observation can be traced to the ingestion run that wrote it and to the request and raw payload of that run. |
| R6 | **Idempotent and transactional ingestion** ([AGENTS.md](../../AGENTS.md#data-and-ingestion-rules)). |
| R7 | **Revision handling:** defined behaviour when a provider revises a published value (policy is an owner decision, §8). |

## 5. Alternatives

| Option | Description | Meets | Trade-offs |
|---|---|---|---|
| **A. Keep the positional `series_key`** | Status quo | — | Fails R1, and fails it dangerously (verified overwrite). **Not viable** for ingestion. |
| **B. Canonical key string on observations** | Replace `series_key` with a key built from dimension **codes**, sorted and including the dataflow, e.g. `ABS,RES_DWELL|FREQ=Q|MEASURE=1|REGION=1RNSW`. Unique `(source_id, canonical_key, period)` | R1, R2, R6 | Smallest change. Facets are only queryable by parsing the string (fails R3). Series-level metadata (unit) is repeated on every observation row. |
| **C. Separate `series` table + JSONB dimensions + promoted facets** | `series(id, source_id, dataset_code, canonical_key, dimensions JSONB, geography_code, frequency, unit, unit_mult, …)` with unique `(source_id, dataset_code, canonical_key)`. `observations(series_id, period, value, status, ingestion_run_id, …)` with unique `(series_id, period)`. `indicators` becomes the measure-level grouping, unique `(source_id, dataset_code, code)` | R1–R6 | One more table and a join. Promoted facets need a mapping per provider. JSONB keeps provider-specific dimensions without schema changes. |
| **D. Fixed typed columns for every dimension** | `measure`, `geography`, `frequency`, `unit`, `adjustment`, … all on observations | R1, R3, R4 | Rigid: each new provider dimension needs a migration and many nullable columns. Fails R2. |
| **E. Entity-attribute-value dimension table** | `series_dimensions(series_id, dimension_id, code)` | R1–R5 | Fully relational and flexible, but every query needs pivots or joins. This complexity isn't justified at the current scale. |

**Provenance sub-options** (for R5), which combine with any of B–E:
- **P1. Run link only:** add `observations.ingestion_run_id`, plus request parameters on `ingestion_runs` (dataflow, key, start and end period, request URL, HTTP status, error message). This is cheap but cannot reproduce a transformation after a bug fix.
- **P2. P1 plus a raw payload:** keep each fetched payload, either as a `raw_payloads` row (JSONB or compressed bytes, plus a content hash) or as a file under the git-ignored `data/` folder, referenced by the run. This makes the data reproducible and auditable, at the cost of storage.

**Revision sub-options** (for R7):
- **V1. Latest value wins:** upsert overwrites, and `ingestion_run_id`/`updated_at` record which run last wrote the value. With P2, earlier values can still be recovered from old payloads.
- **V2. Vintage history:** an `observation_revisions` table (or a bitemporal `valid_from` column) keeps every published value. This is required only if briefs must cite figures "as first published".

## 6. Design by concern

Each concern lists the options and trade-offs, and the proposed choice. All of it is `PROPOSED`. A concern marked **owner** has no recommendation strong enough to settle without the owner.

### 6.1 Provider and dataset identity
Today: `data_sources.name` (free text, unique) is the only provider identity, and nothing records the dataset. `base_url` is altered by `HttpUrl` normalisation ([KI-014](../14_KNOWN_ISSUES.md#ki-014)), so it is not an identity either.

| Question | Options | Trade-off | Proposed |
|---|---|---|---|
| Provider identity | Display `name` vs. a stable machine `code` (e.g. `abs`) | A renamed display label would otherwise change identity | A stable code; the name stays a label |
| Dataset identity (SDMX) | `dataset_code` = agency + dataflow id (`ABS` + `RES_DWELL`) | Flow ids are scoped to an agency, so the agency belongs in it | Agency + dataflow id |
| Dataflow version | (a) part of series identity; (b) recorded on the run/series as metadata only | (a) a version bump forks every series and breaks continuity; (b) keeps continuity but relies on codes keeping their meaning across versions | (b), plus record the version. The current requests name no version (in SDMX REST that means the latest; the resolved version was not checked). **owner** |
| Non-SDMX providers | Same `(source, dataset_code, canonical_key)` shape, with the dataset code and dimensions defined by a per-provider adapter | The adapter must produce stable dimension codes | Same shape |

### 6.2 Structured series dimensions
The canonical key uses dimension **ids and codes** (never labels, never response positions), covers every series-level dimension, excludes the time dimension and all attributes, and sorts by dimension id. Separator characters inside codes must be escaped. Labels go into `dimensions` JSONB for display only.

| Alternative | Trade-off |
|---|---|
| Sort by the DSD key position instead of id | Matches the SDMX key order, but changes if a provider reorders the structure |
| Unique index on the JSONB of codes itself (PostgreSQL `jsonb` equality ignores key order) | No key-building function, but the identity is not a readable string for logs and citations, and depends on JSONB semantics |
| Hash of the key as the unique column | Compact and fixed-length; unreadable without the text kept alongside |
| **Readable text key with a unique index** (proposed) | Readable and portable; needs a well-tested builder and a length limit |

Attributes (`UNIT_MEASURE`, `UNIT_MULT`) are **not** part of identity. They are series metadata; a change to them is a metadata revision (§6.5). SDMX can attach an attribute at dataset, series or observation level, so the transformer must resolve each one at the level the response declares (series level in `RES_DWELL`, observed live).

### 6.3 Observation uniqueness
`UNIQUE (series_id, period)`. This only holds if `period` is **normalised** to one notation per frequency (for SDMX, the `TIME_PERIOD` id as returned, e.g. `2020-Q1`); otherwise the same period written two ways bypasses the constraint. Optional derived `period_start`/`period_end` dates would give range queries and correct ordering across frequencies without changing identity.

### 6.4 Ingestion-run relationships
| Question | Options | Proposed |
|---|---|---|
| Run ↔ request | 1:1 (request metadata on `ingestion_runs`); 1:N (`ingestion_requests` table, for paginated or multi-dataflow runs) | 1:1 now; split later if a run needs several requests. **owner** |
| What `observations.ingestion_run_id` means | Last run that *wrote* the row; last run that *changed* it; or first and last run | **Last run that changed the value or status.** Use `ON CONFLICT (series_id, period) DO UPDATE … WHERE (observations.value, observations.status) IS DISTINCT FROM (excluded.value, excluded.status)`. A re-run of identical data then changes no rows, which is what [AGENTS.md](../../AGENTS.md#data-and-ingestion-rules) means by idempotent |
| Run counts | One `records_processed` number | Inserted / updated / unchanged / skipped counts, so a run's effect is auditable |
| Transactions | — | The run row is committed on its own (`running`); all observations commit in one transaction; the run is then marked `succeeded` or, after a rollback, `failed` with the error |

### 6.5 Historical revisions
V1 and V2 (§5) cover changed values. Two further cases:
- **Withdrawn values:** an upsert never deletes. If a provider drops a period, the old value remains. Options: leave it; mark it `withdrawn` when a run covering that series and period range no longer returns it; or replace the series' rows within the run's period range. Undecided (**owner**, with V1/V2).
- **Metadata revisions** (unit, multiplier, labels): update the `series` row and record the run that changed it. Under V1 the previous metadata is recoverable only from the stored payload (P2).

### 6.6 Missing-value semantics
SDMX distinguishes three cases the current model cannot: an observation **absent** from the response; **present with a null value**; and **present with a status** (e.g. not available or confidential) via `OBS_STATUS`.

| Option | Behaviour | Trade-off |
|---|---|---|
| M1. Skip nulls | Store only non-null values | Simplest; but a later suppression of a published value (value → null) cannot be represented, so a stale value remains |
| **M2. Nullable `value` + `status`** (proposed) | Store the row with `value NULL` and the provider's status | Preserves what the provider asserted; queries and briefs must handle NULL and say "not available" |
| M3. Skip and count | Like M1, but count skipped rows on the run | Auditable, still lossy |

Absent observations are not stored under any option. This is a recommendation only; the decision is [KI-005](../14_KNOWN_ISSUES.md#ki-005)'s (**owner**).

### 6.7 Reproducibility and traceability
A figure in a brief must be traceable as: brief citation → `observations (series_id, period)` → `ingestion_run_id` → run metadata (provider, dataset and resolved version, data key, period range, request URL, retrieval time, HTTP status) → stored raw payload (with a SHA-256 content hash) → **transformer version** (a commit hash or version string recorded on the run). With P2 and a recorded transformer version, a run can be re-transformed after a bug fix and the result compared. Without the transformer version, the payload alone does not explain how a stored value was derived.

### 6.8 Value precision (related)
Not identity, but decided in the same migration. `NUMERIC(20,6)` silently rounds beyond 6 decimal places and rejects values ≥ 10¹⁴ (verified locally, read-only, 2026-12-15), and JSON numbers pass through `float` before `Decimal` ([ADR-0005 review](0005-observation-storage-model.md#technical-review-2026-12-15)). Options: keep `NUMERIC(20,6)`; unconstrained `NUMERIC` (stores the provider's exact digits); or a wider fixed scale. Parsing JSON numbers directly as `Decimal` would avoid the float step. Proposed: unconstrained `NUMERIC` plus `Decimal` parsing, with the unit multiplier stored separately rather than applied. **owner**

## 7. Recommendation (not accepted)

**Option C with P2 and V1**, applied *before* the first real ingestion:

1. A `series` table keyed by `(source_id, dataset_code, canonical_key)`. The canonical key is built from **all** series-dimension codes, sorted by dimension id (§6.2), and stored alongside a `dimensions` JSONB of `{dimension: {code, name}}`. The dataflow version is recorded, not keyed (§6.1).
2. Promote only facets that are clearly needed (`geography_code`, `frequency`) to columns, nullable where a dataflow lacks them. Carry `unit` and `unit_mult` from SDMX attributes.
3. `observations` unique on `(series_id, period)` with a normalised period (§6.3), plus `ingestion_run_id` (last run that changed the row, §6.4) and nullable `status` from `OBS_STATUS`. Missing values per the KI-005 decision; M2 is proposed (§6.6).
4. `ingestion_runs` gains request metadata, the transformer version, per-outcome counts and a reference to the stored raw payload (P2, §6.7).
5. Ingestion writes the run row in its own transaction, then all observations of that run in a single transaction (`INSERT … ON CONFLICT (series_id, period) DO UPDATE … WHERE … IS DISTINCT FROM …`), then marks the run `succeeded` or `failed`.

**Why:** C is the simplest option that meets R1–R6 for multiple providers without per-provider migrations. P2 gives reproducibility, which matters when a brief's figure is questioned. V1 avoids vintage complexity until a product need is confirmed, and P2 keeps the option of reconstructing history open.

**Cost:** one extra table and join, a canonical-key function with thorough unit tests, a period normaliser, and a migration. That migration depends on adopting Alembic first ([ADR-0006](0006-schema-management-create-all.md), [KI-008](../14_KNOWN_ISSUES.md#ki-008)).

## 8. Questions requiring owner approval

1. Accept Option C, or choose another option?
2. Raw-payload retention (P1 or P2)? If P2: in the database or on files, and for how long?
3. Revision policy (V1 latest-wins, or V2 full vintages)? This depends on whether briefs must reproduce figures as originally published. And what happens to values a provider withdraws (§6.5)?
4. Which facets are promoted to columns (proposal: `geography_code`, `frequency`, `unit`, `unit_mult`)?
5. Missing observations: skip them, or store `NULL` plus a status ([KI-005](../14_KNOWN_ISSUES.md#ki-005))? (M2 proposed.)
6. Does `indicators` stay as a measure-level grouping, or is it folded into `series`? Note that some dataflows have no `MEASURE` dimension.
7. Is the dataflow version part of series identity, or recorded metadata only (§6.1)?
8. One request per ingestion run, or several (§6.4)?
9. Value precision: keep `NUMERIC(20,6)` or move to unconstrained `NUMERIC` (§6.8)?

## 9. Consequences if accepted
- Supersedes the identity parts of ADR-0005 (`series_key` semantics and the unique constraint). ADR-0005's choices of `NUMERIC`/`Decimal` and string periods remain.
- Requires: Alembic, a transformer rewrite (KI-006), and updates to [04](../04_DATABASE.md), [06](../06_DATA_PIPELINE.md) and [09 F-006](../09_FEATURES.md#f-006-ingestion-pipeline-planned).
- Until a decision is made, **no ingestion code should write observations** ([AGENTS.md](../../AGENTS.md#data-and-ingestion-rules)).
