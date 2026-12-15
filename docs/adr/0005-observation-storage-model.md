# ADR-0005: Observation storage model

- **Status:** Accepted in code (schema committed in `01440a3`). **Rationale unconfirmed: owner review needed.** Parts of this model are known to be unsafe for ingestion (see [Technical review](#technical-review-2026-12-15)); a revision is **proposed, not accepted**, in [ADR-0007](0007-observation-identity-and-provenance.md).
- **Date:** recorded retroactively 2026-12-13; technical review added 2026-12-15
- **Provenance:** Retroactive, from `backend/app/models/observation.py` (`COMMITTED`) and `backend/app/services/abs_transformer.py` (`IMPLEMENTED · COMMITTED`, `df201b0`). No owner-written rationale exists.

## Context (inferred, not owner-authored)
Statistical series from SDMX sources vary in dimensions and frequency. They must be stored without precision loss and re-ingested without duplication.

## Decision (as observed in code)
- A single **long/narrow** `observations` table: one row per (indicator, series, period).
- `value` stored as `NUMERIC(20,6)` / Python `Decimal`, `NOT NULL`. (The transformer converts via `Decimal(str(v))`; nothing yet writes its output to the table.)
- `period` stored as the SDMX `TIME_PERIOD` **string** (e.g. `2020-Q1`), `String(30)`.
- `geography` stored as a single `NOT NULL` `String(100)`; `status` nullable `String(50)`.
- Uniqueness on `(indicator_id, series_key, period)` (`uq_observation_series_period`).

## Possible rationale (inferred retroactively; not the owner's)
- The long format accommodates any indicator without schema changes.
- `Decimal` avoids binary floating-point error in published statistics.
- String periods preserve source semantics across annual, quarterly and monthly frequencies.
- The unique key was presumably meant to enable idempotent upserts. No upsert exists, and the key does not support one safely (below).

## Alternatives (not recorded as considered by the owner; listed for comparison)
| Option | Pros | Cons |
|---|---|---|
| Wide table per indicator | Simple analytics | Schema change per indicator |
| `DATE` period column | Native range queries | Lossy for quarters and other non-daily periods; needs a convention |
| `FLOAT` values | Smaller, faster | Rounding error |
| JSONB blob per series | Flexible | Hard to query and constrain |

## Technical review (2026-12-15)
Evidence types: **code** = read from the source; **live** = observed against the free ABS API on 2026-12-15 (see [ADR-0007 §3](0007-observation-identity-and-provenance.md#3-evidence)); **probe** = read-only local check; **inferred** = reasoning, not tested.

| Concern | Finding | Evidence | Severity for ingestion |
|---|---|---|---|
| Observation identity | Identity is `(indicator_id, series_key, period)`. `indicators` has no uniqueness, so the same measure can exist twice and the same series can then be stored under two `indicator_id`s ([KI-009](../14_KNOWN_ISSUES.md#ki-009)). | code | High |
| Series-key stability | `series_key` is the positional SDMX-JSON key (`0:1:0`), which indexes into the values *present in that response*. The same series gets different keys in different requests, and an upsert would **overwrite another region's value** ([KI-006](../14_KNOWN_ISSUES.md#ki-006)). | live | **Blocking** |
| Multi-provider compatibility | See *Multi-provider assumptions* below. | code, inferred | High |
| SDMX dimension preservation | Only `MEASURE`, `REGION`, `FREQ` are extracted; any other series dimension is dropped, and a dataflow without these raises `KeyError`. The table can store one geography string and no other dimension. | code | High |
| Attributes | `UNIT_MEASURE`, `UNIT_MULT`, `OBS_STATUS`, `OBS_COMMENT` are returned by ABS and ignored; `status` is always `None`. A value scaled by `UNIT_MULT` would be stored without its multiplier. `indicators.unit` is `NOT NULL` but has no source ([KI-004](../14_KNOWN_ISSUES.md#ki-004)). | live, code | High |
| Decimal precision | `NUMERIC(20,6)` silently **rounds** to 6 decimal places and rejects values ≥ 10¹⁴ (`NumericValueOutOfRange`). Upstream, `response.json()` parses numbers as binary `float` before `Decimal(str(v))`, so digits beyond float precision (~15–17 significant) are already gone. Fine for the RES_DWELL counts; untested for rates, indices or large currency series. | probe, code | Medium |
| Missing observations / nulls | The transformer emits `value=None` for a null observation; the column is `NOT NULL`, so an insert would fail ([KI-005](../14_KNOWN_ISSUES.md#ki-005)). The model cannot distinguish "not in the response", "present but null" and "null with a status such as confidential". | code | High |
| Period representation | Free string, no normalisation, no parsed start/end date. Lexical sort works within one format (`2020-Q1` < `2020-Q2`) but not across formats; the same period written two ways would bypass the unique key. | code, inferred | Medium |
| Historical revisions | No `created_at`/`updated_at`, no run link, no vintage. An overwrite would leave no trace of the earlier value or of when it changed ([KI-009](../14_KNOWN_ISSUES.md#ki-009)). | code | Medium (owner policy) |
| Ingestion provenance | `observations` has no `ingestion_run_id`; `ingestion_runs` stores no request (dataflow, key, period range, URL) and no payload reference. A stored figure cannot be traced to a request. | code | High |

**Update after this review (2026-12-15, `c43d026`):** the transformer was hardened. It now keeps every series dimension, returns `None` instead of raising `KeyError` when `MEASURE`/`REGION`/`FREQ` are absent, resolves attributes at their declared level (`status` carries `OBS_STATUS`; `UNIT_MEASURE`/`UNIT_MULT` are reported), and raises `ValueError` for malformed keys. The **schema is unchanged**, so every storage-side finding above still stands, and `series_key` keeps its positional meaning.

### Multi-provider assumptions
Each of these holds for ABS `RES_DWELL` and is likely to break for another dataflow or provider:
1. **Every series has a geography.** `geography` is `NOT NULL`; series without a geography dimension (or with it implicit in the dataflow) would need an invented value.
2. **Geography is one string.** The transformer produces both a code and a name; the table holds one column, and which one goes there is undecided. Names are labels and can change; codes are the identity.
3. **Unit and frequency belong to the indicator.** In SDMX, `FREQ` is a series dimension and `UNIT_MEASURE` a series attribute, so one measure can have quarterly and monthly series, or different units. `indicators.unit`/`frequency` are at the wrong level.
4. **A measure code identifies an indicator within a source.** Measure codes are scoped to a dataflow (`MEASURE=1` is meaningful only within `RES_DWELL`), and some dataflows have no `MEASURE` dimension at all.
5. **The series key is SDMX-shaped.** Non-SDMX providers have no `series_key` concept; the column's meaning is tied to SDMX-JSON responses.
6. **Periods share one notation.** Other providers may use ISO dates or other notations; without normalisation the same period could be stored twice.

## Consequences
- Idempotency depends on `series_key` being stable. It is **not** ([KI-006](../14_KNOWN_ISSUES.md#ki-006)). **No ingestion should write observations against this model as it stands** ([AGENTS.md](../../AGENTS.md#data-and-ingestion-rules)).
- `value` NOT NULL conflicts with null observations from the transformer ([KI-005](../14_KNOWN_ISSUES.md#ki-005)).
- Period range queries need care. A parsed sort key may be added later.
- If [ADR-0007](0007-observation-identity-and-provenance.md) is accepted, it supersedes the identity parts of this ADR. `NUMERIC`/`Decimal` and string periods would remain, subject to the precision and period-format decisions it raises.
