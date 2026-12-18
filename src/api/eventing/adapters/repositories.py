"""Eventing repositories: the outbox, the processed record and the failures."""

from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Sequence
from uuid import UUID

from sqlalchemy import delete, func, insert, select
from sqlalchemy.dialects import postgresql, sqlite
from sqlalchemy.ext.asyncio import AsyncSession

from api.eventing.adapters.orm import eventing_outbox, eventing_processed
from api.eventing.adapters.serialization import to_message
from api.eventing.domain.models import EventFailure, FailureStatus, OutboxMessage
from api.shared.domain.events import Event
from api.shared.domain.time import utcnow


class AbstractOutboxRepository(ABC):
    @abstractmethod
    async def add(self, events: Sequence[Event]) -> None:
        """Write the events in the current transaction."""

    @abstractmethod
    async def claim(self, limit: int) -> list[OutboxMessage]:
        """The oldest messages, locked until the transaction ends; others skip them."""

    @abstractmethod
    async def delete(self, event_ids: Sequence[UUID]) -> None: ...


class AbstractProcessedRepository(ABC):
    @abstractmethod
    async def exists(self, event_id: UUID, consumer: str) -> bool: ...

    @abstractmethod
    async def claim(self, event_id: UUID, consumer: str) -> bool:
        """Record the handling; False when it was recorded already.

        A concurrent claim of the same pair waits for this transaction to end.
        """


class AbstractFailureRepository(ABC):
    @abstractmethod
    async def get(self, failure_id: UUID) -> EventFailure | None: ...

    @abstractmethod
    async def get_for(self, event_id: UUID, consumer: str) -> EventFailure | None: ...

    @abstractmethod
    async def add(self, failure: EventFailure) -> None: ...

    @abstractmethod
    async def list_page(
        self, *, status: FailureStatus | None, limit: int, offset: int
    ) -> tuple[list[EventFailure], int]: ...


class SqlAlchemyOutboxRepository(AbstractOutboxRepository):
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def add(self, events: Sequence[Event]) -> None:
        if not events:
            return
        rows = [_outbox_row(to_message(event)) for event in events]
        await self._session.execute(insert(eventing_outbox), rows)

    async def claim(self, limit: int) -> list[OutboxMessage]:
        statement = (
            select(eventing_outbox)
            .order_by(eventing_outbox.c.occurred_at, eventing_outbox.c.event_id)
            .limit(limit)
            .with_for_update(skip_locked=True)
        )
        rows = (await self._session.execute(statement)).mappings()
        return [OutboxMessage(**row) for row in rows]

    async def delete(self, event_ids: Sequence[UUID]) -> None:
        if event_ids:
            await self._session.execute(
                delete(eventing_outbox).where(eventing_outbox.c.event_id.in_(event_ids))
            )


class SqlAlchemyProcessedRepository(AbstractProcessedRepository):
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def exists(self, event_id: UUID, consumer: str) -> bool:
        statement = select(eventing_processed.c.event_id).where(
            eventing_processed.c.event_id == event_id,
            eventing_processed.c.consumer == consumer,
        )
        return await self._session.scalar(statement) is not None

    async def claim(self, event_id: UUID, consumer: str) -> bool:
        dialect = postgresql if self._session.get_bind().dialect.name == "postgresql" else sqlite
        statement = (
            dialect.insert(eventing_processed)
            .values(event_id=event_id, consumer=consumer, processed_at=utcnow())
            .on_conflict_do_nothing()
            .returning(eventing_processed.c.event_id)
        )
        return await self._session.scalar(statement) is not None


class SqlAlchemyFailureRepository(AbstractFailureRepository):
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get(self, failure_id: UUID) -> EventFailure | None:
        return await self._session.get(EventFailure, failure_id)

    async def get_for(self, event_id: UUID, consumer: str) -> EventFailure | None:
        statement = select(EventFailure).where(
            EventFailure.event_id == event_id, EventFailure.consumer == consumer
        )
        return await self._session.scalar(statement)

    async def add(self, failure: EventFailure) -> None:
        self._session.add(failure)
        await self._session.flush()

    async def list_page(
        self, *, status: FailureStatus | None, limit: int, offset: int
    ) -> tuple[list[EventFailure], int]:
        conditions = [] if status is None else [EventFailure.status == status]
        total = await self._session.scalar(
            select(func.count()).select_from(EventFailure).where(*conditions)
        )
        statement = (
            select(EventFailure)
            .where(*conditions)
            .order_by(EventFailure.updated_at.desc(), EventFailure.id)
            .limit(limit)
            .offset(offset)
        )
        return list(await self._session.scalars(statement)), total or 0


def _outbox_row(message: OutboxMessage) -> dict[str, object]:
    return {
        "event_id": message.event_id,
        "name": message.name,
        "schema_version": message.schema_version,
        "source": message.source,
        "payload": message.payload,
        "correlation_id": message.correlation_id,
        "causation_id": message.causation_id,
        "occurred_at": message.occurred_at,
    }
