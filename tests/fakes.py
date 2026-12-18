"""In-memory fakes implementing the repository ABCs + a no-op Unit of Work.

Service-layer and router tests run against these instead of a real database.
The fakes implement the *same* ABCs as the SQLAlchemy repositories — keeping
the two in sync is the whole point, so a method added to the ABC must be added
here too (the ``test_uow_wires_modules`` arch test and ABC abstractness guard
against drift).
"""

from __future__ import annotations

from collections.abc import Sequence
from uuid import UUID

from api.catalog.adapters.repositories import AbstractProductRepository
from api.catalog.domain.models import Product
from api.eventing.adapters.repositories import (
    AbstractFailureRepository,
    AbstractOutboxRepository,
    AbstractProcessedRepository,
)
from api.eventing.adapters.serialization import to_message
from api.eventing.adapters.transport import EventTransport
from api.eventing.domain.models import EventDelivery, EventFailure, FailureStatus, OutboxMessage
from api.ordering.adapters.repositories import AbstractOrderRepository
from api.ordering.domain.models import Order
from api.shared.domain.events import Event
from api.shared.domain.time import utcnow
from api.shared.infrastructure.unit_of_work import AbstractUnitOfWork


class FakeProductRepository(AbstractProductRepository):
    def __init__(self, products: list[Product] | None = None) -> None:
        self._by_id: dict[UUID, Product] = {p.id: p for p in (products or [])}

    async def get_by_id(self, product_id: UUID) -> Product | None:
        product = self._by_id.get(product_id)
        return product if product and product.deleted_at is None else None

    async def get_by_sku(self, sku: str) -> Product | None:
        return next(
            (p for p in self._by_id.values() if p.sku == sku and p.deleted_at is None),
            None,
        )

    async def add(self, product: Product) -> Product:
        self._by_id[product.id] = product
        return product

    async def update(self, entity: Product, patch: dict) -> Product:
        entity.apply_patch(patch)
        return entity

    async def soft_delete(self, entity: Product) -> None:
        entity.deleted_at = utcnow()

    async def list_page(
        self, *, search: str | None, limit: int, offset: int
    ) -> tuple[list[Product], int]:
        rows = [p for p in self._by_id.values() if p.deleted_at is None]
        if search:
            rows = [p for p in rows if search.lower() in p.name.lower()]
        rows.sort(key=lambda p: (p.name.lower(), str(p.id)))
        return rows[offset : offset + limit], len(rows)


class FakeOrderRepository(AbstractOrderRepository):
    def __init__(self, orders: list[Order] | None = None) -> None:
        self._by_id: dict[UUID, Order] = {o.id: o for o in (orders or [])}

    async def get_by_id(self, order_id: UUID) -> Order | None:
        order = self._by_id.get(order_id)
        return order if order and order.deleted_at is None else None

    async def add(self, order: Order) -> Order:
        self._by_id[order.id] = order
        return order

    async def update(self, entity: Order, patch: dict) -> Order:
        entity.apply_patch(patch)
        return entity

    async def soft_delete(self, entity: Order) -> None:
        entity.deleted_at = utcnow()

    async def list_for_customer(self, customer_id: UUID) -> list[Order]:
        return [
            o for o in self._by_id.values() if o.customer_id == customer_id and o.deleted_at is None
        ]


# [new-module:fake-repositories]


class FakeOutboxRepository(AbstractOutboxRepository):
    """Holds the committed events themselves, so tests can assert on them."""

    def __init__(self) -> None:
        self.events: list[Event] = []

    async def add(self, events: Sequence[Event]) -> None:
        self.events.extend(events)

    async def claim(self, limit: int) -> list[OutboxMessage]:
        return [to_message(event) for event in self.events[:limit]]

    async def delete(self, event_ids: Sequence[UUID]) -> None:
        removed = set(event_ids)
        self.events = [event for event in self.events if event.event_id not in removed]


class FakeProcessedRepository(AbstractProcessedRepository):
    """Transactional like the real one: a claim counts only once its unit of work commits."""

    def __init__(self) -> None:
        self.committed: set[tuple[UUID, str]] = set()
        self.pending: set[tuple[UUID, str]] = set()

    async def exists(self, event_id: UUID, consumer: str) -> bool:
        return (event_id, consumer) in self.committed | self.pending

    async def claim(self, event_id: UUID, consumer: str) -> bool:
        if await self.exists(event_id, consumer):
            return False
        self.pending.add((event_id, consumer))
        return True

    def commit(self) -> None:
        self.committed |= self.pending
        self.pending.clear()

    def rollback(self) -> None:
        self.pending.clear()


class FakeFailureRepository(AbstractFailureRepository):
    def __init__(self) -> None:
        self.failures: list[EventFailure] = []

    async def get(self, failure_id: UUID) -> EventFailure | None:
        return next((failure for failure in self.failures if failure.id == failure_id), None)

    async def get_for(self, event_id: UUID, consumer: str) -> EventFailure | None:
        return next(
            (
                failure
                for failure in self.failures
                if failure.event_id == event_id and failure.consumer == consumer
            ),
            None,
        )

    async def add(self, failure: EventFailure) -> None:
        self.failures.append(failure)

    async def list_page(
        self, *, status: FailureStatus | None, limit: int, offset: int
    ) -> tuple[list[EventFailure], int]:
        rows = [failure for failure in self.failures if status is None or failure.status == status]
        return rows[offset : offset + limit], len(rows)


class FakeTransport(EventTransport):
    def __init__(self) -> None:
        self.published: list[EventDelivery] = []

    async def publish(self, deliveries: Sequence[EventDelivery]) -> None:
        self.published.extend(deliveries)


class FakeUnitOfWork(AbstractUnitOfWork):
    """Depth-counted no-op UoW holding in-memory repos.

    Reuses the real ``AbstractUnitOfWork`` reentrancy logic (so nested
    ``async with`` behaves exactly like production) but never touches a DB.
    Repos are created once and persist across context entries. The commit
    moves ``collected_events`` to ``eventing_outbox.events``, as the real one
    writes them to the outbox.
    """

    def __init__(
        self,
        *,
        products: list[Product] | None = None,
        orders: list[Order] | None = None,
        # [new-module:fake-uow-parameters]
    ) -> None:
        self._depth = 0
        self.committed = False
        self.rolled_back = False
        self.collected_events = []
        self.catalog_products = FakeProductRepository(products)
        self.ordering_orders = FakeOrderRepository(orders)
        # [new-module:fake-uow-repositories]
        self.eventing_outbox = FakeOutboxRepository()
        self.eventing_processed = FakeProcessedRepository()
        self.eventing_failures = FakeFailureRepository()

    async def _enter(self) -> None:
        return None

    async def _commit(self) -> None:
        await self.eventing_outbox.add(self.collected_events)
        self.collected_events.clear()
        self.eventing_processed.commit()
        self.committed = True

    async def _rollback(self) -> None:
        self.collected_events.clear()
        self.eventing_processed.rollback()
        self.rolled_back = True

    async def _close(self) -> None:
        # A block left without a commit drops what it staged, as a closed session does.
        self.eventing_processed.rollback()
