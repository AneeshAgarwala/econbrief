import json

from backend.app.services.abs_client import fetch_abs_data


def inspect_response():

    response = fetch_abs_data(
        dataflow="ABS,RES_DWELL",
        data_key="1.1+1GSYD+1RNSW.Q",
        start_period="2020-Q1",
        end_period="2020-Q2"
    )

    # Print the top-level structure
    print("TOP LEVEL KEYS:")
    print(response.keys())

    # Inspect the data section
    data = response.get("data", {})

    print("\nDATA KEYS:")
    print(data.keys())

    # Inspect dataset structure
    datasets = data.get("dataSets", [])

    print("\nNUMBER OF DATASETS:")
    print(len(datasets))

    if datasets:
        dataset = datasets[0]

        print("\nFIRST DATASET KEYS:")
        print(dataset.keys())

        print("\nFIRST DATASET SAMPLE:")
        print(json.dumps(dataset, indent=2)[:3000])

    # Inspect structural metadata
    structure = data.get("structure", {})

    print("\nSTRUCTURE KEYS:")
    print(structure.keys())

    print("\nDIMENSIONS:")
    print(json.dumps(
        structure.get("dimensions", {}),
        indent=2
    )[:3000])


if __name__ == "__main__":
    inspect_response()