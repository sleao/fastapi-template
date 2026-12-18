"""Declaring handlers: the two shapes, and who may handle a private event."""

from __future__ import annotations

import pytest

from api.catalog.domain.events._private import ProductCreated
from api.eventing.service_layer.subscriptions import SubscriptionCatalog
from api.shared.infrastructure.subscriptions import EventHandlers, PrivateEventError
from tests.eventing.events import ThingHappened


async def _inline(event, unit_of_work) -> None: ...


async def _run_command(command, unit_of_work) -> None: ...


class TestDeclaring:
    def test_another_modules_private_event_is_refused(self) -> None:
        """GIVEN catalog's private ProductCreated WHEN ordering subscribes THEN PrivateEventError."""
        events = EventHandlers(consumer="ordering")

        with pytest.raises(PrivateEventError):
            events.handle(ProductCreated)(_inline)

    def test_a_module_may_handle_its_own_private_event(self) -> None:
        events = EventHandlers(consumer="catalog")

        events.handle(ProductCreated)(_inline)

        assert [subscription.name for subscription in events.subscriptions] == [
            "catalog.product_created--catalog"
        ]

    def test_an_inline_handler_is_async(self) -> None:
        with pytest.raises(TypeError, match="async"):
            EventHandlers(consumer="tests").handle(ThingHappened)(lambda event, unit_of_work: None)

    def test_a_deferred_handler_is_sync_and_names_its_command_handler(self) -> None:
        events = EventHandlers(consumer="tests")

        with pytest.raises(TypeError, match="runs"):
            events.handle(ThingHappened, deferred=True)(lambda event: None)
        with pytest.raises(TypeError, match="sync"):
            events.handle(ThingHappened, deferred=True, runs=_run_command)(_inline)

    def test_a_consumer_handles_an_event_once(self) -> None:
        events = EventHandlers(consumer="tests")
        events.handle(ThingHappened)(_inline)

        with pytest.raises(TypeError, match="already"):
            events.handle(ThingHappened)(_inline)


class TestCatalog:
    def test_consumers_of_an_event(self) -> None:
        first, second = EventHandlers(consumer="billing"), EventHandlers(consumer="audit")
        first.handle(ThingHappened)(_inline)
        second.handle(ThingHappened)(_inline)

        catalog = SubscriptionCatalog([first, second])

        assert catalog.consumers_of(ThingHappened.name) == ["audit", "billing"]
        assert catalog.consumers_of("nobody.listens") == []
        assert catalog.find("billing", ThingHappened.name) is not None
