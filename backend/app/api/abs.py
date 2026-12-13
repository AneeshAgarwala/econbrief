
from fastapi import APIRouter, HTTPException, Query

from backend.app.services.abs_client import (
    fetch_abs_data,
    ABSAPIError,
    ABSAPITimeoutError
)


router = APIRouter()


@router.get("/data/{dataflow}/{data_key}")
def get_abs_data(
    dataflow: str,
    data_key: str,
    start_period: str = Query(...),
    end_period: str = Query(...)
):
    """
    Retrieve economic and statistical data from ABS.
    """

    try:
        data = fetch_abs_data(
            dataflow=dataflow,
            data_key=data_key,
            start_period=start_period,
            end_period=end_period
        )

        return {
            "source": "Australian Bureau of Statistics",
            "dataflow": dataflow,
            "data": data
        }

    except ABSAPITimeoutError as exc:
        raise HTTPException(
            status_code=504,
            detail=str(exc)
        )

    except ABSAPIError as exc:
        raise HTTPException(
            status_code=502,
            detail=str(exc)
        )
