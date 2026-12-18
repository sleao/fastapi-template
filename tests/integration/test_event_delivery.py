"""An event from catalog's commit to ordering's handler, over procrastinate.

The whole path but Postgres: the in-memory unit of work stands in for the
database, procrastinate's in-memory connector for its queue, and a worker run
to an empty queue for the process that runs handlers.
"""

from __future__ import annotations

import logging
from collections.abc import Iterator

import pytest
from procrastinate.testing import InMemoryConnector

from api.catalog.domain.commands import DiscontinueProduct
from api.catalog.domain.events.public import ProductDiscontinued
from api.catalog.service_layer import commands
from api.entrypoints.eventing import build_subscription_catalog
from api.eventing.adapters.procrastinate_transport import ProcrastinateTransport
from api.eventing.entrypoints.tasks import EventingRuntime, bind_runtime
from api.eventing.service_layer.relay import relay_outbox
from api.shared.infrastructure.tasks import task_app
from tests.factory import create_product
from tests.fakes import FakeUnitOfWork


@pytest.fixture
def queue() -> Iterator[InMemoryConnector]:
    connector = InMemoryConnector()
    with task_app.replace_connector(connector):
        yield connector


async def test_discontinuing_a_product_reaches_ordering(
    queue: InMemoryConnector, caplog: pytest.LogCaptureFixture
) -> None:
    """GIVEN catalog discontinues a product WHEN the relay and a worker run
    THEN ordering handles ProductDiscontinued once, and the outbox is empty."""
    product = create_product()
    unit_of_work = FakeUnitOfWork(products=[product])
    transport = ProcrastinateTransport(task_app)
    catalog = build_subscription_catalog()
    bind_runtime(EventingRuntime(lambda: unit_of_work, catalog, transport))

    await commands.discontinue_product(DiscontinueProduct(product_id=product.id), unit_of_work)
    [event] = unit_of_work.eventing_outbox.events
    await relay_outbox(unit_of_work, transport, catalog, batch_size=10)
    with caplog.at_level(logging.INFO):
        await task_app.run_worker_async(queues=["eventing"], wait=False)

    assert isinstance(event, ProductDiscontinued)
    assert unit_of_work.eventing_outbox.events == []
    assert await unit_of_work.eventing_processed.exists(event.event_id, "ordering")
    deliveries = [job for job in queue.jobs.values() if job["task_name"] == "eventing.deliver"]
    assert [(job["args"]["consumer"], job["status"]) for job in deliveries] == [
        ("ordering", "succeeded")
    ]
    assert any("ProductDiscontinued" in message for message in caplog.messages)
