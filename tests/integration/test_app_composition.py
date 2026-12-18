"""Composition-root wiring: routes mounted, every module's event handlers gathered.

These assertions don't enter the app lifespan, so they need no database.
"""

from __future__ import annotations

from api.catalog.domain.events.public import ProductDiscontinued
from api.entrypoints.eventing import build_subscription_catalog
from api.entrypoints.main import create_app


def test_create_app_mounts_module_routers() -> None:
    app = create_app()
    paths = set(app.openapi()["paths"])
    assert "/products" in paths
    assert "/orders" in paths
    assert "/eventing/failures" in paths
    assert "/healthcheck" in paths


def test_subscription_catalog_routes_catalog_events_to_ordering() -> None:
    """GIVEN every module's handlers WHEN eventing builds its catalog THEN ordering
    consumes catalog's ProductDiscontinued."""
    catalog = build_subscription_catalog()

    assert catalog.consumers_of(ProductDiscontinued.name) == ["ordering"]
