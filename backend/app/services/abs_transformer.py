from decimal import Decimal, InvalidOperation


def transform_abs_response(response: dict) -> list[dict]:
    """
    Convert an ABS SDMX-JSON response into flat observation records.
    """

    data = response.get("data", {})

    datasets = data.get("dataSets", [])

    if not datasets:
        raise ValueError("ABS response contains no datasets.")

    dataset = datasets[0]

    structure = data.get("structure", {})
    dimensions = structure.get("dimensions", {})

    series_dimensions = dimensions.get("series", [])
    observation_dimensions = dimensions.get("observation", [])

    # For this first implementation, require one time dimension.
    if len(observation_dimensions) != 1:
        raise ValueError(
            "Expected exactly one observation dimension."
        )

    time_dimension = observation_dimensions[0]

    if time_dimension.get("id") != "TIME_PERIOD":
        raise ValueError("Expected TIME_PERIOD dimension.")

    time_values = time_dimension.get("values", [])

    records = []

    # Loop through every series.
    for series_key, series_data in dataset.get("series", {}).items():

        # Decode the series key.
        indexes = series_key.split(":")

        series_metadata = {}

        for dimension in series_dimensions:

            position = dimension["keyPosition"]
            index = int(indexes[position])

            values = dimension["values"]

            if index >= len(values):
                raise ValueError(
                    f"Invalid dimension index in series {series_key}"
                )

            series_metadata[dimension["id"]] = values[index]

        # Extract useful dimension information.
        measure = series_metadata["MEASURE"]
        region = series_metadata["REGION"]
        frequency = series_metadata["FREQ"]

        # Loop through observations within this series.
        observations = series_data.get("observations", {})

        for observation_index, observation in observations.items():

            time_index = int(observation_index)

            if time_index >= len(time_values):
                raise ValueError(
                    f"Invalid time index in series {series_key}"
                )

            period = time_values[time_index]["id"]

            # First element represents the observation value.
            raw_value = observation[0] if observation else None

            if raw_value is None:
                value = None
            else:
                try:
                    value = Decimal(str(raw_value))
                except InvalidOperation as exc:
                    raise ValueError(
                        f"Invalid observation value: {raw_value}"
                    ) from exc

            record = {
                "measure_code": measure["id"],
                "measure_name": measure["name"],
                "geography_code": region["id"],
                "geography": region["name"],
                "frequency_code": frequency["id"],
                "series_key": series_key,
                "period": period,
                "value": value,
                "status": None
            }

            records.append(record)

    return records