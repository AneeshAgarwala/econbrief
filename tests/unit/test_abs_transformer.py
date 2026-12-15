from backend.app.services.abs_transformer import (
    transform_abs_response
)


def test_transform_abs_response():

    response = {
        "data": {
            "dataSets": [
                {
                    "series": {
                        "0:0:0": {
                            "observations": {
                                "0": [10009],
                                "1": [9532]
                            }
                        },
                        "0:1:0": {
                            "observations": {
                                "0": [10137],
                                "1": [9623]
                            }
                        }
                    }
                }
            ],
            "structure": {
                "dimensions": {
                    "series": [
                        {
                            "id": "MEASURE",
                            "keyPosition": 0,
                            "values": [
                                {
                                    "id": "1",
                                    "name": "Number of Established House Transfers"
                                }
                            ]
                        },
                        {
                            "id": "REGION",
                            "keyPosition": 1,
                            "values": [
                                {
                                    "id": "1GSYD",
                                    "name": "Greater Sydney"
                                },
                                {
                                    "id": "1RNSW",
                                    "name": "Rest of NSW"
                                }
                            ]
                        },
                        {
                            "id": "FREQ",
                            "keyPosition": 2,
                            "values": [
                                {
                                    "id": "Q",
                                    "name": "Quarterly"
                                }
                            ]
                        }
                    ],
                    "observation": [
                        {
                            "id": "TIME_PERIOD",
                            "values": [
                                {"id": "2020-Q1"},
                                {"id": "2020-Q2"}
                            ]
                        }
                    ]
                }
            }
        }
    }

    records = transform_abs_response(response)

    assert len(records) == 4

    assert records[0]["geography"] == "Greater Sydney"
    assert records[0]["period"] == "2020-Q1"
    assert records[0]["value"] == 10009

    assert records[1]["period"] == "2020-Q2"
    assert records[1]["value"] == 9532

    assert records[2]["geography"] == "Rest of NSW"
    assert records[2]["value"] == 10137