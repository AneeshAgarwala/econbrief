"""Transformer tests against real ABS SDMX-JSON responses.

Fixtures in tests/fixtures/abs/ are unmodified responses from the ABS Data API
(see tests/fixtures/abs/README.md for the exact requests). Malformed inputs are
built by mutating a copy of a real fixture. These tests cover the five ABS
dataflows below only; they do not establish compatibility with other SDMX
providers.
"""

import copy
import json
from decimal import Decimal
from pathlib import Path

import pytest

from backend.app.services.abs_transformer import transform_abs_response

FIXTURES = Path(__file__).resolve().parent.parent / "fixtures" / "abs"


def load(name: str) -> dict:
    # json.load parses numbers as float, like httpx's response.json().
    with open(FIXTURES / f"{name}.json", encoding="utf-8") as f:
        return json.load(f)


def by_key_and_period(records):
    return {(r["series_key"], r["period"]): r for r in records}


# --- RES_DWELL: MEASURE / REGION / FREQ --------------------------------------

def test_res_dwell_two_regions():
    records = by_key_and_period(transform_abs_response(load("res_dwell_gsyd_rnsw")))

    assert set(records) == {
        ("0:0:0", "2020-Q1"), ("0:0:0", "2020-Q2"),
        ("0:1:0", "2020-Q1"), ("0:1:0", "2020-Q2"),
    }

    sydney = records[("0:0:0", "2020-Q1")]
    assert sydney["value"] == Decimal("10009")
    assert sydney["measure_code"] == "1"
    assert sydney["measure_name"] == "Number of Established House Transfers"
    assert sydney["geography_code"] == "1GSYD"
    assert sydney["geography"] == "Greater Sydney"
    assert sydney["frequency_code"] == "Q"
    assert sydney["dimensions"] == {
        "MEASURE": {"code": "1", "name": "Number of Established House Transfers"},
        "REGION": {"code": "1GSYD", "name": "Greater Sydney"},
        "FREQ": {"code": "Q", "name": "Quarterly"},
    }
    # Series-level attributes, as declared by the response.
    assert sydney["unit_measure"] == "NUM"
    assert sydney["unit_mult"] == "0"
    # Observation-level attributes are declared but not set.
    assert sydney["status"] is None
    assert sydney["obs_comment"] is None

    rest_of_nsw = records[("0:1:0", "2020-Q2")]
    assert rest_of_nsw["geography_code"] == "1RNSW"
    assert rest_of_nsw["value"] == Decimal("9623")


def test_series_key_semantics_are_unchanged_and_positional():
    # Rest of NSW requested alone gets "0:0:0", the key Greater Sydney had
    # in the two-region response. series_key is response-relative (KI-006);
    # the transformer reports it as returned and does not reinterpret it.
    alone = transform_abs_response(load("res_dwell_rnsw_only"))

    assert {r["series_key"] for r in alone} == {"0:0:0"}
    assert {r["geography_code"] for r in alone} == {"1RNSW"}
    assert [r["value"] for r in alone] == [Decimal("10137"), Decimal("9623")]


# --- CPI: extra dimensions and a dataset-level attribute ----------------------

def test_cpi_keeps_all_dimensions_and_dataset_attribute():
    records = transform_abs_response(load("cpi_all_groups"))

    assert [r["period"] for r in records] == ["2024-Q1", "2024-Q2"]
    assert [r["value"] for r in records] == [Decimal("95.41"), Decimal("96.41")]

    first = records[0]
    assert list(first["dimensions"]) == ["MEASURE", "INDEX", "TSEST", "REGION", "FREQ"]
    assert first["dimensions"]["INDEX"]["code"] == "10001"
    assert first["dimensions"]["TSEST"]["code"] == "10"
    assert first["geography_code"] == "50"
    assert first["unit_measure"] == "IN"
    # UNIT_MULT is not declared by this dataflow.
    assert first["unit_mult"] is None
    assert first["attributes"]["BASE_PERIOD"] == {
        "code": "25", "name": "Sep 2025 = 100.0"
    }
    assert first["attributes"]["DECIMALS"] is None


# --- BOP: no REGION dimension; null values with OBS_STATUS -------------------

def test_bop_without_region_and_null_values_are_retained():
    records = transform_abs_response(load("bop_not_available"))

    assert len(records) == 2
    for record in records:
        assert record["geography_code"] is None
        assert record["geography"] is None
        assert list(record["dimensions"]) == ["MEASURE", "DATA_ITEM", "TSEST", "FREQ"]
        assert record["dimensions"]["DATA_ITEM"]["code"] == "4710"
        assert record["frequency_code"] == "Q"
        # Null observations are kept, with the provider's status (KI-005).
        assert record["value"] is None
        assert record["status"] == "q"
        assert record["attributes"]["OBS_STATUS"] == {
            "code": "q", "name": "not available"
        }
        assert record["unit_measure"] == "AUD"
        assert record["unit_mult"] == "6"


# --- JV: UNIT_MULT reported, not applied --------------------------------------

def test_jv_reports_unit_multiplier_without_applying_it():
    records = transform_abs_response(load("jv_thousands"))

    assert len(records) == 2
    for record in records:
        assert record["value"] == Decimal("1.1")
        assert record["unit_measure"] == "NUM"
        assert record["unit_mult"] == "3"
        assert record["attributes"]["DECIMALS"] == {"code": "1", "name": "One"}
        assert record["status"] is None


# --- Malformed input (mutated copies of real fixtures) -----------------------

def _with_series_key(fixture: str, new_key: str) -> dict:
    response = copy.deepcopy(load(fixture))
    series = response["data"]["dataSets"][0]["series"]
    old_key = next(iter(series))
    series[new_key] = series.pop(old_key)
    return response


@pytest.mark.parametrize("bad_key", ["0:0", "0:0:0:0", "", "0:x:0", "0:-1:0"])
def test_malformed_series_key_raises_value_error(bad_key):
    with pytest.raises(ValueError, match="Series key"):
        transform_abs_response(_with_series_key("res_dwell_rnsw_only", bad_key))


def test_out_of_range_dimension_index_raises_value_error():
    with pytest.raises(ValueError, match="Invalid dimension index"):
        transform_abs_response(_with_series_key("res_dwell_rnsw_only", "0:5:0"))


def test_out_of_range_attribute_index_raises_value_error():
    response = copy.deepcopy(load("bop_not_available"))
    series = next(iter(response["data"]["dataSets"][0]["series"].values()))
    series["observations"]["0"] = [None, 7, None]

    with pytest.raises(ValueError, match="OBS_STATUS"):
        transform_abs_response(response)


def test_out_of_range_time_index_raises_value_error():
    response = copy.deepcopy(load("res_dwell_rnsw_only"))
    series = next(iter(response["data"]["dataSets"][0]["series"].values()))
    series["observations"]["9"] = [1]

    with pytest.raises(ValueError, match="Invalid time index"):
        transform_abs_response(response)


def test_missing_attribute_section_is_tolerated():
    response = copy.deepcopy(load("res_dwell_rnsw_only"))
    del response["data"]["structure"]["attributes"]

    records = transform_abs_response(response)

    assert records[0]["attributes"] == {}
    assert records[0]["unit_measure"] is None
    assert records[0]["status"] is None
