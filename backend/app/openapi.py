"""Print the API's OpenAPI schema as JSON, for generating frontend types.

Usage: uv run python -m app.openapi > ../frontend/openapi.json
"""

import json
import sys

from app.main import create_app


def main() -> None:
    json.dump(create_app().openapi(), sys.stdout, indent=2, sort_keys=True)
    sys.stdout.write("\n")


if __name__ == "__main__":
    main()
