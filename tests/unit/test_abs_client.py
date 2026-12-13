
import httpx
import pytest

from backend.app.services.abs_client import (
    fetch_abs_data,
    ABSAPIError,
    ABSAPITimeoutError
)



def test_fetch_abs_data_success(monkeypatch):

    def mock_get(*args, **kwargs):
        request = httpx.Request(
            "GET",
            "https://data.api.abs.gov.au"
        )

        return httpx.Response(
            200,
            json={"message": "test data"},
            request=request
        )

    monkeypatch.setattr(httpx, "get", mock_get)

    result = fetch_abs_data(
        dataflow="ABS,RES_DWELL",
        data_key="1.1+1GSYD+1RNSW.Q",
        start_period="2020-Q1",
        end_period="2020-Q2"
    )

    assert result == {"message": "test data"}



def test_fetch_abs_data_server_error(monkeypatch):

    def mock_get(*args, **kwargs):
        request = httpx.Request(
            "GET",
            "https://data.api.abs.gov.au"
        )

        return httpx.Response(
            503,
            request=request
        )

    monkeypatch.setattr(httpx, "get", mock_get)

    with pytest.raises(ABSAPIError):
        fetch_abs_data(
            dataflow="ABS,RES_DWELL",
            data_key="1.1+1GSYD+1RNSW.Q",
            start_period="2020-Q1",
            end_period="2020-Q2"
        )


def test_fetch_abs_data_timeout(monkeypatch):

    def mock_get(*args, **kwargs):
        raise httpx.TimeoutException("Request timed out")

    monkeypatch.setattr(httpx, "get", mock_get)

    with pytest.raises(ABSAPITimeoutError):
        fetch_abs_data(
            dataflow="ABS,RES_DWELL",
            data_key="1.1+1GSYD+1RNSW.Q",
            start_period="2020-Q1",
            end_period="2020-Q2"
        )
