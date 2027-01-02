"""The frontend's OpenAPI document: operator routes and the schemas only they use are out."""

from __future__ import annotations

from api.entrypoints.openapi import frontend_document


def _reference(name: str) -> dict[str, str]:
    return {"$ref": f"#/components/schemas/{name}"}


def test_operator_operations_and_their_schemas_are_left_out() -> None:
    """Of an operator-tagged route beside a frontend one, only the frontend route and the schemas it
    reaches, directly or not, remain."""
    document = {
        "paths": {
            "/books": {"get": {"tags": ["library"], "responses": {"200": _reference("Page")}}},
            "/eventing/failures": {
                "get": {"tags": ["eventing"], "responses": {"200": _reference("Failure")}}
            },
        },
        "components": {
            "schemas": {
                "Page": {"properties": {"items": {"items": _reference("Book")}}},
                "Book": {"properties": {}},
                "Failure": {"properties": {}},
            }
        },
    }

    filtered = frontend_document(document)

    assert list(filtered["paths"]) == ["/books"]
    assert set(filtered["components"]["schemas"]) == {"Page", "Book", "PaginationMeta"}


def test_the_shared_wire_models_are_in_with_no_route_using_them() -> None:
    """With no route (a project with no module yet), PaginationMeta, which the frontend's pagination
    builds on, is still in the document."""
    filtered = frontend_document({"paths": {}, "components": {"schemas": {}}})

    assert "hasNextPage" in filtered["components"]["schemas"]["PaginationMeta"]["properties"]
