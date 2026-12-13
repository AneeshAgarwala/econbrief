
import httpx


BASE_URL = "https://data.api.abs.gov.au/rest"


class ABSAPIError(Exception):
    """Raised when communication with the ABS API fails."""


class ABSAPITimeoutError(ABSAPIError):
    """Raised when the ABS API takes too long to respond."""


def fetch_abs_data(
    dataflow: str,
    data_key: str,
    start_period: str,
    end_period: str
):
    """
    Retrieve statistical data from the ABS API.
    """

    url = f"{BASE_URL}/data/{dataflow}/{data_key}"

    params = {
        "startPeriod": start_period,
        "endPeriod": end_period,
        "format": "jsondata"
    }

    headers = {
        "Accept": "application/vnd.sdmx.data+json"
    }

    try:
        response = httpx.get(
            url,
            params=params,
            headers=headers,
            timeout=20.0
        )

        response.raise_for_status()

        return response.json()

    except httpx.TimeoutException as exc:
        raise ABSAPITimeoutError(
            "The ABS API request timed out."
        ) from exc

    except httpx.HTTPStatusError as exc:
        raise ABSAPIError(
            f"The ABS API returned HTTP "
            f"{exc.response.status_code}."
        ) from exc

    except httpx.RequestError as exc:
        raise ABSAPIError(
            "Could not connect to the ABS API."
        ) from exc

    except ValueError as exc:
        raise ABSAPIError(
            "The ABS API returned an invalid JSON response."
        ) from exc
