"""Print the API's OpenAPI document as JSON, without starting a server.

``just web-api-types`` feeds it to ``openapi-typescript``, which writes
``web/src/shared/api/schema.gen.ts``: the frontend's wire types come from the
same Pydantic schemas the routers serialise with, so a renamed field breaks
``tsc`` instead of a screen.

    PYTHONPATH=src uv run python -m api.entrypoints.openapi > openapi.json
"""

from __future__ import annotations

import json
import sys

from api.entrypoints.main import create_app


def main() -> None:
    document = create_app().openapi()
    json.dump(document, sys.stdout, indent=2, sort_keys=True)
    sys.stdout.write("\n")


if __name__ == "__main__":
    main()
