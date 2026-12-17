# EconBrief — Data Catalogue

**Version:** 0.1 (draft, before verification) · **Last updated:** 17 December 2026
**Related:** [Spec.md](Spec.md) §4 · [Architecture.md](Architecture.md) · [PLAN.md](PLAN.md) §13 (D2, D3)

> ⚠️ **Nothing in this catalogue has been verified yet.** Dataflow IDs, table IDs, series keys and licence terms come from general knowledge of ABS and RBA publications. Every row must be checked against the live sources in Phase 1 before ingestion is built. The **Verified** column tracks this.

**Status key:** ✅ Verified · 🟡 Expected (to verify) · ⬜ Unknown (to find)

---

## 1. Sources

| Source | Access method | Base URL (to verify) | Format | Licence (to verify) | Attribution wording |
|---|---|---|---|---|---|
| Australian Bureau of Statistics (ABS) | ABS Data API (SDMX REST) | `https://data.api.abs.gov.au/rest/` 🟡 | SDMX-CSV / SDMX-JSON | CC BY 4.0 🟡 | ⬜ |
| Reserve Bank of Australia (RBA) | Statistical tables (download) | `https://www.rba.gov.au/statistics/tables/` 🟡 | CSV / XLSX | ⬜ Check the RBA copyright and disclaimer page | ⬜ |

**Rule:** where both sources publish a series (e.g. CPI measures in RBA table G1), **ABS is the primary source** and the RBA table is used only for cross-checking.

---

## 2. Field definitions

| Field | Meaning |
|---|---|
| **Indicator ID** | EconBrief's internal identifier, stable and in `kebab-case` |
| **Source ref** | ABS dataflow ID or RBA table ID |
| **Series key** | ABS SDMX key or RBA series ID. ⬜ means not found yet. |
| **Freq** | M = monthly, Q = quarterly, D = daily, E = event-based (changes on policy decisions) |
| **SA** | Versions to ingest: SA = seasonally adjusted, T = trend, O = original |
| **Unit** | Unit as published |
| **History** | Expected start of the series 🟡 |
| **Verified** | Status of the row as a whole |

---

## 3. Indicators

These are the candidates from Spec.md §4.2: 26 indicators across the four confirmed themes (D3). The target is 20–30 (D2), so some may be dropped during verification.

### 3.1 Inflation and prices

| Indicator ID | Indicator | Source | Source ref | Series key | Freq | SA | Unit | History | Verified |
|---|---|---|---|---|---|---|---|---|---|
| `cpi-headline` | CPI, all groups: annual and quarterly % change | ABS | `CPI` 🟡 | ⬜ | Q | O (SA for q/q) 🟡 | Index; % change | 1948 🟡 | ⬜ |
| `cpi-trimmed-mean` | Trimmed mean | ABS | `CPI` 🟡 | ⬜ | Q | SA | % change | 1980s 🟡 | ⬜ |
| `cpi-weighted-median` | Weighted median | ABS | `CPI` 🟡 | ⬜ | Q | SA | % change | 1980s 🟡 | ⬜ |
| `cpi-housing` | CPI: housing group | ABS | `CPI` 🟡 | ⬜ | Q | O | Index; % change | ⬜ | ⬜ |
| `cpi-food` | CPI: food and non-alcoholic beverages | ABS | `CPI` 🟡 | ⬜ | Q | O | Index; % change | ⬜ | ⬜ |
| `cpi-transport` | CPI: transport group | ABS | `CPI` 🟡 | ⬜ | Q | O | Index; % change | ⬜ | ⬜ |
| `cpi-monthly` | Monthly CPI | ABS | ⬜ (depends on monthly CPI transition) | ⬜ | M | ⬜ | Index; % change | ~2018 🟡 | ⬜ |
| `ppi-final-demand` | Producer Price Index: final demand | ABS | `PPI` 🟡 | ⬜ | Q | O | Index; % change | ⬜ | ⬜ |

### 3.2 Labour market

| Indicator ID | Indicator | Source | Source ref | Series key | Freq | SA | Unit | History | Verified |
|---|---|---|---|---|---|---|---|---|---|
| `unemployment-rate` | Unemployment rate | ABS | `LF` 🟡 | ⬜ | M | SA, T, O | % | 1978 🟡 | ⬜ |
| `employment-growth` | Employed persons: % change | ABS | `LF` 🟡 | ⬜ | M | SA, T | Persons ('000); % change | 1978 🟡 | ⬜ |
| `participation-rate` | Participation rate | ABS | `LF` 🟡 | ⬜ | M | SA, T | % | 1978 🟡 | ⬜ |
| `underemployment-rate` | Underemployment rate | ABS | `LF` 🟡 | ⬜ | M | SA, T | % | 1978 🟡 | ⬜ |
| `hours-worked` | Monthly hours worked in all jobs | ABS | `LF` 🟡 | ⬜ | M | SA, T | Hours (million) | ⬜ | ⬜ |
| `wpi-growth` | Wage Price Index: annual % change | ABS | `WPI` 🟡 | ⬜ | Q | SA | % change | 1997 🟡 | ⬜ |
| `job-vacancies` | Job vacancies | ABS | `JV` 🟡 | ⬜ | Q | SA | Number ('000) | ⬜ (note the 2008–09 suspension) | ⬜ |

### 3.3 Economic growth

| Indicator ID | Indicator | Source | Source ref | Series key | Freq | SA | Unit | History | Verified |
|---|---|---|---|---|---|---|---|---|---|
| `gdp-real-growth` | Real GDP growth (q/q, y/y) | ABS | `ANA_AGG` 🟡 | ⬜ | Q | SA, T | Chain volume ($m); % change | 1959 🟡 | ⬜ |
| `gdp-per-capita` | Real GDP per capita | ABS | `ANA_AGG` 🟡 | ⬜ | Q | SA | Chain volume ($); % change | ⬜ | ⬜ |
| `household-consumption` | Household final consumption expenditure | ABS | `ANA_AGG` 🟡 | ⬜ | Q | SA | Chain volume ($m); % change | ⬜ | ⬜ |
| `business-investment` | Private business investment | ABS | ⬜ (`ANA_EXP` or similar) | ⬜ | Q | SA | Chain volume ($m) | ⬜ | ⬜ |
| `household-saving-ratio` | Household saving ratio | ABS | ⬜ | ⬜ | Q | SA | % | ⬜ | ⬜ |
| `gdp-nominal` | Nominal GDP | ABS | `ANA_AGG` 🟡 | ⬜ | Q | SA | Current prices ($m) | ⬜ | ⬜ |

### 3.4 Interest rates and monetary policy

| Indicator ID | Indicator | Source | Source ref | Series key | Freq | SA | Unit | History | Verified |
|---|---|---|---|---|---|---|---|---|---|
| `cash-rate-target` | Cash rate target | RBA | F1.1 🟡 | ⬜ | E / D | O | % p.a. | 1990 🟡 | ⬜ |
| `bank-bill-90d` | 90-day bank accepted bills | RBA | F1.1 🟡 | ⬜ | D / M | O | % p.a. | ⬜ | ⬜ |
| `govt-bond-3y` | 3-year Australian Government bond yield | RBA | F2 🟡 | ⬜ | D / M | O | % p.a. | ⬜ | ⬜ |
| `govt-bond-10y` | 10-year Australian Government bond yield | RBA | F2 🟡 | ⬜ | D / M | O | % p.a. | ⬜ | ⬜ |
| `housing-rate-variable` | Outstanding variable housing lending rate (owner-occupier) | RBA | F5 / F6 ⬜ | ⬜ | M | O | % p.a. | ⬜ (series break when new data collection began) | ⬜ |

**Count:** 8 + 7 + 6 + 5 = **26 indicators**.

---

## 4. Known methodology issues to record

These need checking and, if confirmed, must appear in each indicator's guidance (Spec.md GUID-1) and as chart annotations (EXPL-6).

| Indicator(s) | Issue | Status |
|---|---|---|
| CPI (quarterly and monthly) | The ABS move to a complete monthly CPI affects which series is canonical | ⬜ |
| CPI | Re-weighting, rebasing and past methodology changes (e.g. the GST introduction in 2000) | ⬜ |
| Labour Force | Sample redesigns, the COVID-19 period, revisions to seasonal factors | ⬜ |
| Job vacancies | Survey suspension, 2008–09 | 🟡 |
| National Accounts | Annual benchmark revisions, chain-volume re-referencing | ⬜ |
| Housing lending rates | Break between the older and newer RBA data collections | ⬜ |
| Cash rate | Daily data from 1990. Event-based changes are shown as a step series. | 🟡 |

---

## 5. Verification checklist (Phase 1)

For each indicator:

- [ ] Find the exact dataflow or table, and the series key
- [ ] Confirm the frequency, unit and available seasonal adjustment versions
- [ ] Confirm the history start, and any breaks or gaps
- [ ] Fetch a sample and save it to `backend/tests/fixtures/`
- [ ] Compare the latest value with the published release
- [ ] Record the licence and attribution wording
- [ ] Set **Verified** to ✅

---

## 6. Deferred indicators (after the pilot, D3)

| Theme | Candidates |
|---|---|
| External sector | Trade balance, terms of trade, trade-weighted index, AUD/USD |
| Housing | Residential property prices, dwelling approvals, housing credit growth |
| Population | Estimated resident population, population growth |
