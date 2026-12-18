"""The relay: committed events from the outbox to the transport, once per consumer."""

from __future__ import annotations

import logging

from api.eventing.adapters.transport import EventTransport
from api.eventing.domain.models import EventDelivery
from api.eventing.service_layer.subscriptions import SubscriptionCatalog
from api.shared.infrastructure.unit_of_work import AbstractUnitOfWork

logger = logging.getLogger(__name__)


async def relay_outbox(
    unit_of_work: AbstractUnitOfWork,
    transport: EventTransport,
    catalog: SubscriptionCatalog,
    *,
    batch_size: int,
) -> int:
    """Publish the outbox in batches until it is empty; the number of events relayed.

    A batch's rows are deleted only once the transport took it, so a crash in
    between publishes it again: consumers see each event at least once.
    """
    relayed = 0
    while True:
        async with unit_of_work:
            messages = await unit_of_work.eventing_outbox.claim(batch_size)
            deliveries = [
                EventDelivery(consumer, message)
                for message in messages
                for consumer in catalog.consumers_of(message.name)
            ]
            await transport.publish(deliveries)
            await unit_of_work.eventing_outbox.delete([message.event_id for message in messages])
            await unit_of_work.commit()
        relayed += len(messages)
        if len(messages) < batch_size:
            break
    if relayed:
        logger.info("eventing.relayed events=%d", relayed)
    return relayed
