"""The relay: outbox to transport, once per consumer, rows deleted once published."""

from __future__ import annotations

from collections.abc import Sequence

import pytest

from api.eventing.adapters.transport import EventTransport
from api.eventing.domain.models import EventDelivery
from api.eventing.service_layer.relay import relay_outbox
from api.eventing.service_layer.subscriptions import SubscriptionCatalog
from api.shared.infrastructure.subscriptions import EventHandlers
from tests.eventing.events import FollowUpRecorded, ThingHappened
from tests.factory import create_thing_happened
from tests.fakes import FakeTransport, FakeUnitOfWork


async def _inline(event, unit_of_work) -> None: ...


def _catalog() -> SubscriptionCatalog:
    billing, audit = EventHandlers(consumer="billing"), EventHandlers(consumer="audit")
    billing.handle(ThingHappened)(_inline)
    audit.handle(ThingHappened)(_inline)
    return SubscriptionCatalog([billing, audit])


class _BrokenTransport(EventTransport):
    async def publish(self, deliveries: Sequence[EventDelivery]) -> None:
        raise ConnectionError("queue down")


class TestRelay:
    async def test_each_event_goes_to_each_consumer_once(self) -> None:
        """GIVEN two committed events, one with two consumers and one with none
        WHEN the relay runs THEN two deliveries go out and the outbox is empty."""
        unit_of_work = FakeUnitOfWork()
        handled = create_thing_happened()
        unhandled = FollowUpRecorded(thing_id=handled.thing_id)
        await unit_of_work.eventing_outbox.add([handled, unhandled])
        transport = FakeTransport()

        relayed = await relay_outbox(unit_of_work, transport, _catalog(), batch_size=1)

        assert relayed == 2
        assert sorted(delivery.consumer for delivery in transport.published) == [
            "audit",
            "billing",
        ]
        assert unit_of_work.eventing_outbox.events == []

    async def test_a_failed_publish_keeps_the_outbox(self) -> None:
        unit_of_work = FakeUnitOfWork()
        await unit_of_work.eventing_outbox.add([create_thing_happened()])

        with pytest.raises(ConnectionError):
            await relay_outbox(unit_of_work, _BrokenTransport(), _catalog(), batch_size=10)

        assert len(unit_of_work.eventing_outbox.events) == 1
