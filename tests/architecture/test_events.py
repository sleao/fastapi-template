"""Events: where each module keeps them, who may handle them, and that every
module's handlers reach eventing.

A public event is a contract another module depends on, so the public set must
be exactly the events another module handles; a private one belongs to its
module alone.
"""

from __future__ import annotations

import importlib
import pkgutil
from pathlib import Path

import pytest

import api
from api.entrypoints.eventing import EVENT_HANDLERS, build_subscription_catalog
from api.shared.domain.events import Event, declaring_module, is_public

PROJECT_ROOT = Path(__file__).resolve().parents[2]
SOURCE_ROOT = PROJECT_ROOT / "src" / "api"
BUSINESS_MODULES = sorted(
    path.parents[2].name for path in SOURCE_ROOT.glob("*/domain/events/__init__.py")
)


def _all_event_classes() -> list[type[Event]]:
    for module_info in pkgutil.walk_packages(api.__path__, prefix="api."):
        if ".domain.events" in module_info.name:
            importlib.import_module(module_info.name)
    found: list[type[Event]] = []
    pending = list(Event.__subclasses__())
    while pending:
        event_type = pending.pop()
        if event_type not in found:
            found.append(event_type)
            pending.extend(event_type.__subclasses__())
    return [event_type for event_type in found if declaring_module(event_type) is not None]


@pytest.mark.parametrize("module_name", BUSINESS_MODULES)
def test_events_package_splits_public_and_private(module_name: str) -> None:
    events_package = SOURCE_ROOT / module_name / "domain" / "events"
    assert (events_package / "public.py").exists(), f"{module_name} has no events/public.py"
    assert (events_package / "_private.py").exists(), f"{module_name} has no events/_private.py"


def test_every_module_with_events_hands_its_handlers_to_eventing() -> None:
    consumers = {module_handlers.consumer for module_handlers in EVENT_HANDLERS}
    assert set(BUSINESS_MODULES) <= consumers, (
        f"missing from api.entrypoints.eventing.EVENT_HANDLERS: {set(BUSINESS_MODULES) - consumers}"
    )


def test_event_names_are_unique() -> None:
    names = [event_type.name for event_type in _all_event_classes()]
    duplicates = {name for name in names if names.count(name) > 1}
    assert not duplicates, f"event names used twice: {duplicates}"


def test_public_events_have_a_foreign_handler() -> None:
    """GIVEN every subscription WHEN an event is public THEN some other module handles it."""
    foreign_handled = {
        subscription.event_type
        for subscription in build_subscription_catalog().subscriptions
        if subscription.consumer != declaring_module(subscription.event_type)
    }
    unhandled = [
        event_type.__qualname__
        for event_type in _all_event_classes()
        if is_public(event_type) and event_type not in foreign_handled
    ]
    assert not unhandled, f"public but no other module handles them, make them private: {unhandled}"
