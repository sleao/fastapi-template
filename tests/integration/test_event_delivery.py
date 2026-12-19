"""An event from one module's commit to another module's handler, over procrastinate.

The whole path but Postgres: the in-memory unit of work stands in for the
database, procrastinate's in-memory connector for its queue, and a worker run
to an empty queue for the process that runs handlers. ``billing`` (the
producer) and ``shipping`` (the consumer) are written here as modules write
them: a command handler that records an event, and ``EventHandlers`` with an
inline handler.
"""

from __future__ import annotations

from collections.abc import Iterator
from uuid import UUID, uuid4

import pytest
from procrastinate.testing import InMemoryConnector

from api.eventing.adapters.procrastinate_transport import ProcrastinateTransport
from api.eventing.entrypoints.tasks import EventingRuntime, bind_runtime
from api.eventing.service_layer.relay import relay_outbox
from api.eventing.service_layer.subscriptions import SubscriptionCatalog
from api.shared.infrastructure.subscriptions import EventHandlers
from api.shared.infrastructure.tasks import task_app
from api.shared.infrastructure.unit_of_work import AbstractUnitOfWork
from tests.eventing.events import InvoiceSettled
from tests.fakes import FakeUnitOfWork


async def settle_invoice(invoice_id: UUID, unit_of_work: AbstractUnitOfWork) -> None:
    """billing's command handler: the change and its event commit together."""
    async with unit_of_work:
        unit_of_work.collected_events.append(InvoiceSettled(invoice_id=invoice_id))
        await unit_of_work.commit()


shipped: list[UUID] = []
shipping_events = EventHandlers(consumer="shipping")


@shipping_events.handle(InvoiceSettled)
async def release_shipment(event: InvoiceSettled, unit_of_work: AbstractUnitOfWork) -> None:
    shipped.append(event.invoice_id)


@pytest.fixture
def queue() -> Iterator[InMemoryConnector]:
    connector = InMemoryConnector()
    with task_app.replace_connector(connector):
        yield connector


async def test_a_public_event_reaches_the_other_modules_handler(queue: InMemoryConnector) -> None:
    """GIVEN billing settles an invoice WHEN the relay and a worker run
    THEN shipping handles InvoiceSettled once, and the outbox is empty."""
    invoice_id = uuid4()
    unit_of_work = FakeUnitOfWork()
    transport = ProcrastinateTransport(task_app)
    catalog = SubscriptionCatalog([shipping_events])
    bind_runtime(EventingRuntime(lambda: unit_of_work, catalog, transport))
    shipped.clear()

    await settle_invoice(invoice_id, unit_of_work)
    [event] = unit_of_work.eventing_outbox.events
    await relay_outbox(unit_of_work, transport, catalog, batch_size=10)
    await task_app.run_worker_async(queues=["eventing"], wait=False)

    assert shipped == [invoice_id]
    assert unit_of_work.eventing_outbox.events == []
    assert await unit_of_work.eventing_processed.exists(event.event_id, "shipping")
    deliveries = [job for job in queue.jobs.values() if job["task_name"] == "eventing.deliver"]
    assert [(job["args"]["consumer"], job["status"]) for job in deliveries] == [
        ("shipping", "succeeded")
    ]
