# ABS SDMX-JSON fixtures

Unmodified responses from the ABS Data API, retrieved on **2026-12-15** with the
same request shape as `backend/app/services/abs_client.fetch_abs_data`:
`GET https://data.api.abs.gov.au/rest/data/{dataflow}/{key}?startPeriod=…&endPeriod=…&format=jsondata`,
`Accept: application/vnd.sdmx.data+json`. Saved with `json.dump(indent=1)`; content otherwise as received.

| File | Dataflow | Key | Period | Why it is here |
|---|---|---|---|---|
| `res_dwell_gsyd_rnsw.json` | `ABS,RES_DWELL` | `1.1GSYD+1RNSW.Q` | 2020-Q1..Q2 | Baseline: `MEASURE`/`REGION`/`FREQ`; series attributes `UNIT_MEASURE`, `UNIT_MULT` |
| `res_dwell_rnsw_only.json` | `ABS,RES_DWELL` | `1.1RNSW.Q` | 2020-Q1..Q2 | Same series as above gets a different positional key (`0:0:0`) ([KI-006](../../../docs/14_KNOWN_ISSUES.md#ki-006)) |
| `cpi_all_groups.json` | `ABS,CPI` | `1.10001.10.50.Q` | 2024-Q1..Q2 | Five dimensions (`INDEX`, `TSEST`); dataset-level attribute `BASE_PERIOD`; observation attribute `DECIMALS` |
| `bop_not_available.json` | `ABS,BOP` | `1.4710.10.Q` | 2023-Q1..Q2 | No `REGION` dimension; null values with `OBS_STATUS = q` ("not available"); `UNIT_MULT = 6` |
| `jv_thousands.json` | `ABS,JV` | `M2.7.O.10.AUS.Q` | 2023-Q1..Q2 | `UNIT_MULT = 3` (thousands) and `DECIMALS` set on observations |

The ABS may revise these values or structures; the fixtures record what was
returned on the retrieval date and are not refreshed automatically.

Source: Australian Bureau of Statistics. ABS material is generally released under
Creative Commons Attribution 4.0 International (see the ABS copyright page; not
re-checked for these specific dataflows).
