"""Print the OpenAPI document of the routes the frontend calls, without a server.

``just api-types`` feeds it to ``openapi-typescript``, which writes
``web/src/shared/api/schema.gen.ts``: the frontend's wire types come from the
same Pydantic schemas the routers serialise with, so a renamed field breaks
``tsc`` instead of a screen.

Routes tagged with one of ``OPERATOR_TAGS`` are left out: they are for staff
through Swagger (``/eventing/failures``), not for the frontend, and leaving
them out keeps the types the same whether a project has eventing or not.
The shared wire models the frontend builds on (``SHARED_WIRE_MODELS``) are in
the document even before a route uses them.

    PYTHONPATH=src uv run python -m api.entrypoints.openapi > openapi.json
"""

from __future__ import annotations

import json
import sys
from typing import Any

from pydantic import BaseModel

from api.entrypoints.main import create_app
from api.shared.entrypoints.schemas import PaginationMeta

OPERATOR_TAGS = frozenset({"eventing"})
SHARED_WIRE_MODELS: tuple[type[BaseModel], ...] = (PaginationMeta,)
SCHEMA_REFERENCE = "#/components/schemas/"


def frontend_document(document: dict[str, Any]) -> dict[str, Any]:
    """``document`` without the operator-only operations, nor the schemas only they used."""
    paths: dict[str, Any] = {}
    for path, operations in document.get("paths", {}).items():
        kept = {
            method: operation
            for method, operation in operations.items()
            if not OPERATOR_TAGS.intersection(operation.get("tags", ()))
        }
        if kept:
            paths[path] = kept
    schemas: dict[str, Any] = document.get("components", {}).get("schemas", {})
    used: set[str] = set()
    pending = _references(paths)
    while pending:
        name = pending.pop()
        if name not in used:
            used.add(name)
            pending |= _references(schemas[name])
    for model in SHARED_WIRE_MODELS:
        if model.__name__ not in used:
            used.add(model.__name__)
            schemas = {**schemas, model.__name__: _wire_schema(model)}
    components = {
        **document.get("components", {}),
        "schemas": {name: schema for name, schema in schemas.items() if name in used},
    }
    return {**document, "paths": paths, "components": components}


def _wire_schema(model: type[BaseModel]) -> dict[str, Any]:
    """The model's schema as a response carries it: by alias, in serialisation mode."""
    return model.model_json_schema(
        by_alias=True, mode="serialization", ref_template=SCHEMA_REFERENCE + "{model}"
    )


def _references(node: Any) -> set[str]:
    if isinstance(node, dict):
        found = {
            reference.removeprefix(SCHEMA_REFERENCE)
            for key, reference in node.items()
            if key == "$ref" and reference.startswith(SCHEMA_REFERENCE)
        }
        return found.union(*(_references(value) for value in node.values()))
    if isinstance(node, list):
        return set().union(*(_references(value) for value in node))
    return set()


def main() -> None:
    document = frontend_document(create_app().openapi())
    json.dump(document, sys.stdout, indent=2, sort_keys=True)
    sys.stdout.write("\n")


if __name__ == "__main__":
    main()
