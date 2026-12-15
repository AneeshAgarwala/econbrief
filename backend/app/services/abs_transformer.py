from decimal import Decimal, InvalidOperation


# Attributes surfaced as top-level record fields. Every other attribute the
# response declares is still kept, generically, in record["attributes"].
# Values are SDMX codes; UNIT_MULT is reported, never applied to the value.
_NAMED_ATTRIBUTES = {
    "UNIT_MEASURE": "unit_measure",
    "UNIT_MULT": "unit_mult",
    "OBS_STATUS": "status",
    "OBS_COMMENT": "obs_comment",
}


def _decode_series_key(series_key: str, dimension_count: int) -> list[int]:
    """
    Split a positional SDMX-JSON series key ("0:1:0") into indexes.

    The key must have exactly one non-negative integer per series dimension.
    """

    parts = series_key.split(":") if series_key else []

    if len(parts) != dimension_count:
        raise ValueError(
            f"Series key {series_key!r} has {len(parts)} part(s); "
            f"expected {dimension_count}."
        )

    indexes = []

    for part in parts:
        if not (part.isascii() and part.isdigit()):
            raise ValueError(
                f"Series key {series_key!r} contains a non-numeric "
                f"or negative part {part!r}."
            )
        indexes.append(int(part))

    return indexes


def _resolve_attributes(definitions: list, indexes, context: str) -> dict:
    """
    Map attribute value indexes to {"code", "name"} using the structure's
    attribute definitions for one level (dataSet, series or observation).

    A missing or null index means the attribute is not set: the result is None.
    """

    resolved = {}
    indexes = indexes or []

    for position, definition in enumerate(definitions):
        index = indexes[position] if position < len(indexes) else None

        if index is None:
            resolved[definition["id"]] = None
            continue

        values = definition.get("values", [])

        if not isinstance(index, int) or not 0 <= index < len(values):
            raise ValueError(
                f"Invalid index {index!r} for attribute "
                f"{definition['id']} in {context}."
            )

        value = values[index]
        resolved[definition["id"]] = {
            "code": value.get("id"),
            "name": value.get("name"),
        }

    return resolved


def _code(entry):
    return entry["code"] if entry else None


def transform_abs_response(response: dict) -> list[dict]:
    """
    Convert an ABS SDMX-JSON response into flat observation records.

    Each record keeps:
    - every series dimension, generically, in "dimensions" ({id: {code, name}});
    - the convenience fields measure_*, geography*, frequency_code, which are
      None when the dataflow has no MEASURE, REGION or FREQ dimension;
    - "series_key": the positional key exactly as returned. It is only
      meaningful within this one response and must not be used as a stable
      series identity (KI-006, ADR-0007);
    - "value" as Decimal, or None for a null observation (null observations
      are retained; how to persist them is undecided, KI-005);
    - SDMX attributes resolved at the level the response declares them
      (dataset, series or observation), in "attributes", with UNIT_MEASURE,
      UNIT_MULT, OBS_STATUS and OBS_COMMENT also exposed as top-level codes.

    Only the first dataset is read. Tested against ABS responses only.
    """

    data = response.get("data", {})

    datasets = data.get("dataSets", [])

    if not datasets:
        raise ValueError("ABS response contains no datasets.")

    dataset = datasets[0]

    structure = data.get("structure", {})
    dimensions = structure.get("dimensions", {})
    attribute_definitions = structure.get("attributes", {})

    series_dimensions = sorted(
        dimensions.get("series", []),
        key=lambda dimension: dimension["keyPosition"]
    )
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

    dataset_attributes = _resolve_attributes(
        attribute_definitions.get("dataSet", []),
        dataset.get("attributes"),
        "the dataset"
    )

    records = []

    # Loop through every series.
    for series_key, series_data in dataset.get("series", {}).items():

        # Decode the series key.
        indexes = _decode_series_key(series_key, len(series_dimensions))

        series_metadata = {}

        for dimension in series_dimensions:

            index = indexes[dimension["keyPosition"]]

            values = dimension["values"]

            if index >= len(values):
                raise ValueError(
                    f"Invalid dimension index in series {series_key}"
                )

            series_metadata[dimension["id"]] = {
                "code": values[index]["id"],
                "name": values[index].get("name"),
            }

        series_attributes = _resolve_attributes(
            attribute_definitions.get("series", []),
            series_data.get("attributes"),
            f"series {series_key}"
        )

        # Convenience fields. None when the dataflow lacks the dimension.
        measure = series_metadata.get("MEASURE")
        region = series_metadata.get("REGION")
        frequency = series_metadata.get("FREQ")

        # Loop through observations within this series.
        observations = series_data.get("observations", {})

        for observation_index, observation in observations.items():

            time_index = int(observation_index)

            if not 0 <= time_index < len(time_values):
                raise ValueError(
                    f"Invalid time index in series {series_key}"
                )

            period = time_values[time_index]["id"]

            # First element represents the observation value;
            # the rest are observation-level attribute indexes.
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

            observation_attributes = _resolve_attributes(
                attribute_definitions.get("observation", []),
                observation[1:] if observation else [],
                f"series {series_key}, period {period}"
            )

            attributes = {
                **dataset_attributes,
                **series_attributes,
                **observation_attributes,
            }

            record = {
                "measure_code": measure["code"] if measure else None,
                "measure_name": measure["name"] if measure else None,
                "geography_code": region["code"] if region else None,
                "geography": region["name"] if region else None,
                "frequency_code": frequency["code"] if frequency else None,
                "dimensions": dict(series_metadata),
                "series_key": series_key,
                "period": period,
                "value": value,
                "attributes": attributes,
            }

            for attribute_id, field in _NAMED_ATTRIBUTES.items():
                record[field] = _code(attributes.get(attribute_id))

            records.append(record)

    return records
