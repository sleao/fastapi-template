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

import api
from api.entrypoints.eventing import EVENT_HANDLERS, build_subscription_catalog
from api.shared.domain.events import Event, declaring_module, is_public

PROJECT_ROOT = Path(__file__).resolve().parents[2]
SOURCE_ROOT = PROJECT_ROOT / "src" / "api"
BUSINESS_MODULES = sorted(
    path.parents[2].name for path in SOURCE_ROOT.glob("*/domain/events/__init__.py")
)


def _all_event_classes() -> list[type[Event]]:
    """Every event a module declares, read off its ``domain.events`` modules.

    Not ``Event.__subclasses__()``: ``@dataclass(slots=True)`` replaces each
    class with a new one, and the discarded original stays a subclass until the
    garbage collector runs, so walking subclasses sees some events twice,
    depending on when collection last ran.
    """
    found: list[type[Event]] = []
    for module_info in pkgutil.walk_packages(api.__path__, prefix="api."):
        if ".domain.events" not in module_info.name:
            continue
        events_module = importlib.import_module(module_info.name)
        for value in vars(events_module).values():
            if (
                isinstance(value, type)
                and issubclass(value, Event)
                and value is not Event
                and value.__module__ == events_module.__name__
                and declaring_module(value) is not None
            ):
                found.append(value)
    return found


def test_events_package_splits_public_and_private() -> None:
    """Every module with events has both files (none at all is fine: a new project)."""
    missing = [
        f"{module_name}/domain/events/{file_name}"
        for module_name in BUSINESS_MODULES
        for file_name in ("public.py", "_private.py")
        if not (SOURCE_ROOT / module_name / "domain" / "events" / file_name).exists()
    ]
    assert not missing, f"missing: {missing}"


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
