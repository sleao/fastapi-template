"""Every module's handlers reach eventing, and a public event has a foreign handler.

A public event is a contract another module depends on, so the public set must
be exactly the events another module handles; a private one belongs to its
module alone.
"""

from __future__ import annotations

from api.entrypoints.eventing import EVENT_HANDLERS, build_subscription_catalog
from api.shared.domain.events import declaring_module, is_public
from tests.architecture.modules import modules_with
from tests.architecture.test_events import all_event_classes


def test_every_module_with_handlers_hands_them_to_eventing() -> None:
    """A module without ``entrypoints/event_handlers.py`` (one made before eventing was
    added) subscribes to nothing, and is not required here."""
    consumers = {module_handlers.consumer for module_handlers in EVENT_HANDLERS}
    with_handlers = set(modules_with("entrypoints/event_handlers.py"))
    assert with_handlers <= consumers, (
        f"missing from api.entrypoints.eventing.EVENT_HANDLERS: {with_handlers - consumers}"
    )


def test_public_events_have_a_foreign_handler() -> None:
    """GIVEN every subscription WHEN an event is public THEN some other module handles it."""
    foreign_handled = {
        subscription.event_type
        for subscription in build_subscription_catalog().subscriptions
        if subscription.consumer != declaring_module(subscription.event_type)
    }
    unhandled = [
        event_type.__qualname__
        for event_type in all_event_classes()
        if is_public(event_type) and event_type not in foreign_handled
    ]
    assert not unhandled, f"public but no other module handles them, make them private: {unhandled}"
