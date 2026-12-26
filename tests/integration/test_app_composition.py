"""Composition-root wiring: routes mounted, every module's event handlers gathered.

These assertions don't enter the app lifespan, so they need no database.
"""

from __future__ import annotations

# [eventing-only]
from api.entrypoints.eventing import EVENT_HANDLERS, build_subscription_catalog

# [/eventing-only]
from api.entrypoints.main import create_app


def test_create_app_mounts_the_system_routes() -> None:
    paths = set(create_app().openapi()["paths"])

    # [eventing-only]
    assert "/eventing/failures" in paths
    # [/eventing-only]
    assert "/healthcheck" in paths


# [eventing-only]


def test_every_gathered_handler_reaches_the_subscription_catalog() -> None:
    """GIVEN every module's handlers WHEN eventing builds its subscription catalog THEN it holds
    each of their subscriptions."""
    declared = [
        subscription
        for module_handlers in EVENT_HANDLERS
        for subscription in module_handlers.subscriptions
    ]

    assert build_subscription_catalog().subscriptions == declared


# [/eventing-only]
