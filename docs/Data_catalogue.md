# EconBrief — Data Catalogue

**Version:** 1.0 (verified) · **Last verified:** 18 December 2026
**Related:** [Spec.md](Spec.md) §4 · [Architecture.md](Architecture.md) · [PLAN.md](PLAN.md) §13 (D2, D3)

✅ **Every series below was checked against the live sources on 18 December 2026.** It was ingested end to end, and its latest stored value matched the published value (46 of 46 series, `python -m app.spotcheck`). The definitions in code are in `backend/app/services/catalogue_data.py`, which is the source of truth.

---

## 1. Sources and licences

| Source | Access | Base URL | Format | Licence | Required attribution |
|---|---|---|---|---|---|
| Australian Bureau of Statistics (ABS) | ABS Data API (SDMX REST) | `https://data.api.abs.gov.au/rest/data/ABS,{dataflow}/{key}` | SDMX-CSV (`format=csvfile`) | CC BY 4.0 ✅ | Attribute to the ABS. See the ABS guidance "Attributing ABS material". |
| Reserve Bank of Australia (RBA) | Statistical table CSVs | `https://www.rba.gov.au/statistics/tables/csv/{table}-data.csv` | CSV with 10 metadata rows | CC BY 4.0 ✅ | "Source: Reserve Bank of Australia [year]" or "Source: RBA [year]". Must not imply RBA endorsement. |

**Third-party data in RBA tables:** F1.1 bank bill rates come from ASX, F5 lending rates from CANSTAR, and F6 from APRA. The RBA terms allow their use with attribution and no implied endorsement. Show the original source in the guidance (Phase 3).

**Source rules:**

- ABS is the primary source, except for headline CPI annual and quarterly % change, which come from RBA table G1 as published (decision of 18 December 2026).
- The ABS API returns **unrounded** values, e.g. 4.83083193 for an unemployment rate published as 4.8. EconBrief stores the exact value plus the `DECIMALS` attribute, and displays values at published precision (Brand.md §3.2).
- RBA tables date each period by its last day. EconBrief stores the period's first day.

---

## 2. Decisions recorded during verification

| Topic | Decision |
|---|---|
| Canonical CPI | **Quarterly is the main series.** The ABS complete monthly CPI (dataflow `CPI` v2.0.0) starts only in April 2024 (annual change from April 2025), and the old Monthly CPI Indicator (`CPI_M`) ended in September 2025. Monthly series are included as separate, labelled extras. |
| Headline CPI % change | Taken from RBA G1 (`GCPIAGYP`, `GCPIAGQP`) as published. ABS `CPI` v2.0.0 has no published annual change for the quarterly original series. |
| Rates frequency | Monthly. The cash rate target is the monthly average (F1.1, from August 1990). Daily data (F1 from 2011, F2 from 2013) is not stored. |
| Bond yields | F2.1 monthly, from 2013 only. This is shorter than the 20-year guideline, and is accepted for the pilot. |
| Housing rates | Both: the rate actually paid on outstanding loans (F6, from 2019) and the advertised standard variable rate (F5, from 1959) |

---

## 3. Indicators and series

There are **26 indicators and 46 series**. ★ marks each indicator's default series.

Columns are: ID, source, dataset or table, key, frequency, adjustment, unit, first period, and latest value at verification.

### 3.1 Inflation and prices

| Series ID | Src | Dataset | Key | Freq | Adj | Unit | From | Latest |
|---|---|---|---|---|---|---|---|---|
| ★ `cpi-headline-yy-q` | RBA | G1 | `GCPIAGYP` | Q | Original | % | 1923 Q2 | 3.9 (2026 Q3) |
| `cpi-headline-qq-q` | RBA | G1 | `GCPIAGQP` | Q | Original | % | 1922 Q3 | 1.3 |
| `cpi-headline-index-q` | ABS | CPI | `1.10001.10.50.Q` | Q | Original | Index (Sep 2025 = 100) | 1948 Q3 | 103.64 |
| `cpi-headline-yy-m` | ABS | CPI | `3.10001.10.50.M` | M | Original | % | Apr 2025 | 4.9 (Oct 2026) |
| `cpi-headline-index-m` | ABS | CPI | `1.10001.10.50.M` | M | Original | Index | Apr 2024 | 104.91 |
| ★ `cpi-trimmed-mean-yy-q` | ABS | CPI_Q | `3.999902.20.50.Q` | Q | SA | % | 1983 Q1 | 3.7 |
| `cpi-trimmed-mean-qq-q` | ABS | CPI_Q | `2.999902.20.50.Q` | Q | SA | % | 1982 Q2 | 1.0 |
| `cpi-trimmed-mean-yy-m` | ABS | CPI | `3.999902.20.50.M` | M | SA | % | Apr 2025 | 3.8 |
| ★ `cpi-weighted-median-yy-q` | ABS | CPI_Q | `3.999903.20.50.Q` | Q | SA | % | 1983 Q1 | 3.6 |
| `cpi-weighted-median-qq-q` | ABS | CPI_Q | `2.999903.20.50.Q` | Q | SA | % | 1982 Q2 | 1.0 |
| `cpi-weighted-median-yy-m` | ABS | CPI | `3.999903.20.50.M` | M | SA | % | Apr 2025 | 3.4 |
| ★ `cpi-housing-index-q` | ABS | CPI | `1.20003.10.50.Q` | Q | Original | Index | 1972 Q3 | 104.94 |
| ★ `cpi-food-index-q` | ABS | CPI | `1.20001.10.50.Q` | Q | Original | Index | 1972 Q3 | 103.27 |
| ★ `cpi-transport-index-q` | ABS | CPI | `1.20005.10.50.Q` | Q | Original | Index | 1972 Q3 | 105.16 |
| ★ `ppi-final-demand-yy-q` | ABS | PPI_FD | `3.TOT.TOT.TOTXE.Q` | Q | Original | % | 1999 Q3 | 3.6 |
| `ppi-final-demand-qq-q` | ABS | PPI_FD | `2.TOT.TOT.TOTXE.Q` | Q | Original | % | 1998 Q4 | 1.1 |

**ABS key order:** `CPI` and `CPI_Q` use MEASURE.INDEX.TSEST.REGION.FREQ (MEASURE: 1 index, 2 % change on the previous period, 3 % change on a year earlier; REGION 50 = Australia or weighted average of eight capital cities). `PPI_FD` uses MEASURE.INDEX.SOURCE.DESTINATION.FREQ.

### 3.2 Labour market

| Series ID | Src | Dataset | Key | Freq | Adj | Unit | From | Latest (Nov 2026) |
|---|---|---|---|---|---|---|---|---|
| ★ `unemployment-rate-sa` | ABS | LF | `M13.3.1599.20.AUS.M` | M | SA | % | Feb 1978 | 4.83 |
| `unemployment-rate-trend` / `-orig` | ABS | LF | `M13.3.1599.30/10.AUS.M` | M | Trend / Orig | % | Feb 1978 | 4.82 / 4.49 |
| ★ `employment-sa` (+ `-trend`, `-orig`) | ABS | LF | `M3.3.1599.{20,30,10}.AUS.M` | M | all | persons ('000) | Feb 1978 | 14,731.1 |
| ★ `participation-rate-sa` (+ `-trend`, `-orig`) | ABS | LF | `M12.3.1599.{20,30,10}.AUS.M` | M | all | % | Feb 1978 | 66.53 |
| ★ `underemployment-rate-sa` (+ `-trend`, `-orig`) | ABS | LF_UNDER | `M23.3.1599.{20,30,10}.AUS.M` | M | all | % | Feb 1978 | 6.28 |
| ★ `hours-worked-sa` (+ `-trend`) | ABS | LF_HOURS | `M18.3.1599.TOT.{20,30}.AUS.M` | M | SA, Trend | hours ('000) | Jul 1978 | 1,996,683.8 |
| ★ `wpi-yy-q` | ABS | WPI | `3.THRPEB.7.TOT.20.AUS.Q` | Q | SA | % | 1998 Q3 | 3.5 (2026 Q3) |
| `wpi-qq-q` | ABS | WPI | `2.THRPEB.7.TOT.20.AUS.Q` | Q | SA | % | 1997 Q4 | 1.1 |
| ★ `job-vacancies-sa` | ABS | JV | `M1.7.TOT.20.AUS.Q` | Q | SA | vacancies ('000) | 1979 Q2 | 325 (2026 Q3) |

**ABS key order:** `LF` and `LF_UNDER` use MEASURE.SEX.AGE.TSEST.REGION.FREQ (SEX 3 = persons, AGE 1599 = all ages). `LF_HOURS` adds HOURS before TSEST. `WPI` uses MEASURE.INDEX.SECTOR.INDUSTRY.TSEST.REGION.FREQ (THRPEB = total hourly rates of pay excluding bonuses, SECTOR 7 = private and public). `JV` uses MEASURE.SECTOR.INDUSTRY.TSEST.REGION.FREQ.

### 3.3 Economic growth

| Series ID | Src | Dataset | Key | Freq | Adj | Unit | From | Latest (2026 Q3) |
|---|---|---|---|---|---|---|---|---|
| ★ `gdp-real-qq-sa` | ABS | ANA_AGG | `M2.GPM.20.AUS.Q` | Q | SA | % | 1959 Q4 | 0.3 |
| `gdp-real-level-sa` | ABS | ANA_AGG | `M1.GPM.20.AUS.Q` | Q | SA | $ million (CVM) | 1959 Q3 | 720,867 |
| ★ `gdp-per-capita-sa` | ABS | ANA_AGG | `M1.GPM_PCA.20.AUS.Q` | Q | SA | $ (CVM) | 1973 Q3 | 25,664 |
| ★ `household-consumption-sa` | ABS | ANA_EXP | `VCH.FCE.PHS.20.AUS.Q` | Q | SA | $ million (CVM) | 1959 Q3 | 378,694 |
| ★ `business-investment-sa` | ABS | ANA_EXP | `VCH.GFC_PBI.PSS.20.AUS.Q` | Q | SA | $ million (CVM) | 1985 Q3 | 98,614 |
| ★ `household-saving-ratio-sa` | ABS | ANA_AGG | `M7.HSR.20.AUS.Q` | Q | SA | % | 1959 Q3 | 5.1 |
| ★ `gdp-nominal-sa` | ABS | ANA_AGG | `M3.GPM.20.AUS.Q` | Q | SA | $ million (current prices) | 1959 Q3 | 760,160 |

**ABS key order:** `ANA_AGG` uses MEASURE.DATA_ITEM.TSEST.REGION.FREQ. `ANA_EXP` uses MEASURE.DATA_ITEM.SECTOR.TSEST.REGION.FREQ (PHS = households, PSS = private).

### 3.4 Interest rates and monetary policy

| Series ID | Src | Table | Series ID at source | Freq | Unit | From | Latest |
|---|---|---|---|---|---|---|---|
| ★ `cash-rate-target-m` | RBA | F1.1 | `FIRMMCRT` | M (monthly average) | % p.a. | Aug 1990 | 4.83 (Nov 2026) |
| ★ `bank-bill-90d-m` | RBA | F1.1 | `FIRMMBAB90` | M | % p.a. | Jun 1969 | 4.93 |
| ★ `govt-bond-3y-m` | RBA | F2.1 | `FCMYGBAG3` | M | % p.a. | Sep 2013 | 4.653 |
| ★ `govt-bond-10y-m` | RBA | F2.1 | `FCMYGBAG10` | M | % p.a. | May 2013 | 4.993 |
| ★ `housing-rate-outstanding-m` | RBA | F6 | `FLRHOOVA` | M | % p.a. | Jul 2019 | 6.5 (Oct 2026) |
| ★ `housing-rate-standard-m` | RBA | F5 | `FILRHLBVS` | M | % p.a. | Jan 1959 | 9.27 (Nov 2026) |

---

## 4. Known methodology issues

These feed into each indicator's guidance (Spec.md GUID-1) and the series-break annotations on charts (EXPL-6). The breaks and their official references are recorded in `backend/app/services/guidance_data.py`. "Drafted" means taken from the official notes and awaiting the creator's review.

| Indicator(s) | Issue | Status |
|---|---|---|
| CPI | The ABS moved to a complete monthly CPI, with reference base Sep 2025 = 100. The Monthly CPI Indicator (`CPI_M`) ended in September 2025. | ✅ Verified |
| CPI | From the September quarter 1998 the CPI excludes mortgage interest charges, which it had included since 1986, and counts new dwelling prices instead. Source: RBA Bulletin, October 1998. | 🟡 Drafted |
| CPI groups | GST introduction also marked on the housing, food and transport indexes | 🟡 Drafted |
| Trimmed mean, weighted median | Exclude interest charges and the tax changes of 1999–2000. The stored ABS quarterly changes equal RBA table G1's series of that name in all 178 shared quarters (checked 25 December 2026). | ✅ Verified |
| CPI | GST introduction (mid-2000), annual weight updates from the December quarter 2017, start of the complete monthly CPI (October 2025) | 🟡 Drafted |
| Job vacancies | Five missing quarters from 2008 Q3, during the survey suspension. Ingestion reports them as an allowed gap. | ✅ Verified |
| Housing lending rates | F6 (new data collection) starts July 2019. F5 is an advertised indicator rate, not the rate actually paid. | ✅ Verified |
| Bond yields | The current F2.1 table starts in 2013. Earlier history is in separate RBA historical files, which are not ingested. | ✅ Verified |
| Labour Force | Supplementary survey effect (July 2014 to April 2026), the COVID-19 period (from April 2020), survey modernisation (May to September 2026). Earlier redesigns are not recorded. | 🟡 Drafted |
| Wage Price Index | Forward-factor seasonal adjustment, June quarter 2020 to March quarter 2022 | 🟡 Drafted |
| Job vacancies | Redesigned sample from November 2009; small employers modelled from November 2023 | 🟡 Drafted |
| National Accounts | Annual balancing of the GDP measures from 1994-95; revisions | 🟡 Drafted |
| National Accounts | Chain-volume re-referencing in the September quarter 2026 release | ⬜ Not confirmed: the ABS page was offline on 24 December 2026 |

**Precision.** The sources drop trailing zeros (`1` for 1.0) and often do not state decimal places. `catalogue_data.py` records the published precision of those series, taken from the most digits in each series' history. It affects display only: stored values and CSV values are unchanged.

---

## 5. How to verify a new series

1. Find the dataflow and key (ABS) or the table and series ID (RBA). For ABS, `?lastNObservations=1&format=csvfilewithlabels` shows the labels for each code.
2. Add it to `catalogue_data.py` with its expected source unit, frequency and multiplier.
3. Run `uv run python -m app.ingest --series <id>`. Validation rejects unit, frequency or multiplier mismatches.
4. Run `uv run python -m app.spotcheck` and confirm the series reports MATCH.
5. Add a row to this catalogue.

---

## 6. Deferred indicators (after the pilot, D3)

| Theme | Candidates |
|---|---|
| External sector | Trade balance, terms of trade (`ANA_AGG` TTR is available), trade-weighted index, AUD/USD |
| Housing | Residential property prices, dwelling approvals, housing credit growth |
| Population | Estimated resident population, population growth |
