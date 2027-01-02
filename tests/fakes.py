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

from api.entrypoints.unit_of_work import EVENT_PUBLISHERS

# [eventing-only]
from api.eventing.adapters.repositories import (
    AbstractFailureRepository,
    AbstractOutboxRepository,
    AbstractProcessedRepository,
)
from api.eventing.adapters.serialization import to_message
from api.eventing.adapters.transport import EventTransport
from api.eventing.domain.models import EventDelivery, EventFailure, FailureStatus, OutboxMessage

# [/eventing-only]
from api.shared.domain.events import Event
from api.shared.domain.time import utcnow
from api.shared.infrastructure.unit_of_work import AbstractUnitOfWork, EventPublisher


class FakeRepository[EntityType]:
    """What every module's fake repository shares: lookup by id, add, update, soft delete.

    A module's fake subclasses it beside its abstract repository
    (``class FakeThingRepository(FakeRepository[Thing], AbstractThingRepository)``)
    and adds only its own queries.
    """

    def __init__(self, entities: list[EntityType] | None = None) -> None:
        self._by_id: dict[UUID, EntityType] = {entity.id: entity for entity in (entities or [])}

    async def get_by_id(self, entity_id: UUID) -> EntityType | None:
        return self.find(entity_id)

    async def add(self, entity: EntityType) -> EntityType:
        self._by_id[entity.id] = entity
        return entity

    async def update(self, entity: EntityType, patch: dict) -> EntityType:
        entity.apply_patch(patch)
        return entity

    async def soft_delete(self, entity: EntityType) -> None:
        entity.deleted_at = utcnow()

    def seed(self, *entities: EntityType) -> None:
        """Store ``entities`` as they are, synchronously: what a ``given`` step does."""
        self._by_id.update({entity.id: entity for entity in entities})

    def find(self, entity_id: UUID) -> EntityType | None:
        """``get_by_id``, synchronously: what a ``then`` step reads."""
        entity = self._by_id.get(entity_id)
        return entity if entity is not None and entity.deleted_at is None else None

    def find_including_deleted(self, entity_id: UUID) -> EntityType | None:
        """``find``, soft-deleted entities included: what a ``then`` step reads to
        tell a soft delete from a row that is gone."""
        return self._by_id.get(entity_id)

    def _live(self) -> list[EntityType]:
        return [entity for entity in self._by_id.values() if entity.deleted_at is None]


# [new-module:fake-repositories]
# [eventing-only]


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


# [/eventing-only]
class FakeUnitOfWork(AbstractUnitOfWork):
    """Depth-counted no-op UoW holding in-memory repos.

    Reuses the real ``AbstractUnitOfWork`` reentrancy logic (so nested
    ``async with`` behaves exactly like production) but never touches a DB.
    Repos are created once and persist across context entries. The commit hands
    ``collected_events`` to the app's publishers, as the real one does, and
    keeps them in ``published_events`` for tests to assert on.
    """

    def __init__(
        self,
        # [new-module:fake-uow-parameters]
        publishers: Sequence[EventPublisher] = EVENT_PUBLISHERS,
    ) -> None:
        self._depth = 0
        self.committed = False
        self.rolled_back = False
        self.collected_events = []
        self.published_events: list[Event] = []
        self.publishers = tuple(publishers)
        # [new-module:fake-uow-repositories]
        # [eventing-only]
        self.eventing_outbox = FakeOutboxRepository()
        self.eventing_processed = FakeProcessedRepository()
        self.eventing_failures = FakeFailureRepository()
        # [/eventing-only]

    async def _enter(self) -> None:
        return None

    async def _commit(self) -> None:
        await self._publish_collected_events()
        self.published_events.extend(self.collected_events)
        self.collected_events.clear()
        # [eventing-only]
        self.eventing_processed.commit()
        # [/eventing-only]
        self.committed = True

    async def _rollback(self) -> None:
        self.collected_events.clear()
        # [eventing-only]
        self.eventing_processed.rollback()
        # [/eventing-only]
        self.rolled_back = True

    async def _close(self) -> None:
        # A block left without a commit drops what it staged, as a closed session does.
        # [eventing-only]
        self.eventing_processed.rollback()
        # [/eventing-only]
        return None
