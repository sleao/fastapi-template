"""Every module's router is mounted: each of its routes is live in the app."""

from __future__ import annotations

import importlib

import pytest

from api.entrypoints.main import create_app
from tests.architecture.modules import modules_with

LIVE_ROUTES = {
    (path, method)
    for path, operations in create_app().openapi()["paths"].items()
    for method in operations
}


@pytest.mark.parametrize("module", modules_with("entrypoints/api.py"))
def test_module_routes_are_live(module: str) -> None:
    router = importlib.import_module(f"api.{module}.entrypoints.api").router
    declared = {
        (route.path, method.lower())
        for route in router.routes
        for method in getattr(route, "methods", ())
    }
    missing = declared - LIVE_ROUTES
    assert not missing, f"{module}'s routes are not mounted in create_app(): {missing}"
