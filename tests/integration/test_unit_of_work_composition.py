"""Handlers composed under one unit of work commit or roll back as one.

This is how a module's command calls another module's façade handler: both
enter the same depth-counted unit of work, the inner ``commit()`` only records
intent, and the outermost block decides. It runs the real
``SqlAlchemyUnitOfWork`` on in-memory SQLite with a publisher that records what
each commit publishes: a commit publishes its events, a rollback none.
"""

from __future__ import annotations

from collections.abc import Sequence
from uuid import uuid4

import pytest
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from api.shared.domain.events import Event
from api.shared.infrastructure.unit_of_work import AbstractUnitOfWork, SqlAlchemyUnitOfWork
from tests.events import InvoiceSettled
from tests.factory import create_thing_happened


class ShipmentRefusedError(Exception):
    pass


class PublishedEvents:
    """An ``EventPublisher`` that keeps what each commit hands it."""

    def __init__(self) -> None:
        self.events: list[Event] = []

    async def __call__(self, unit_of_work: AbstractUnitOfWork, events: Sequence[Event]) -> None:
        self.events.extend(events)


async def settle_invoice(unit_of_work: AbstractUnitOfWork) -> Event:
    """The other module's façade command: callable alone, or inside a caller's transaction."""
    async with unit_of_work:
        event = InvoiceSettled(invoice_id=uuid4())
        unit_of_work.collected_events.append(event)
        await unit_of_work.commit()
    return event


async def dispatch_shipment(unit_of_work: AbstractUnitOfWork, *, refuse: bool = False) -> None:
    """The calling module's command: settles through the façade, then does its own part."""
    async with unit_of_work:
        await settle_invoice(unit_of_work)
        unit_of_work.collected_events.append(create_thing_happened())
        if refuse:
            raise ShipmentRefusedError
        await unit_of_work.commit()


@pytest.fixture
def published() -> PublishedEvents:
    return PublishedEvents()


@pytest.fixture
def unit_of_work(
    session_factory: async_sessionmaker[AsyncSession], published: PublishedEvents
) -> SqlAlchemyUnitOfWork:
    return SqlAlchemyUnitOfWork(session_factory, publishers=[published])


class TestComposedHandlers:
    async def test_both_changes_commit_together(
        self, unit_of_work: SqlAlchemyUnitOfWork, published: PublishedEvents
    ) -> None:
        """A command that calls another's façade handler: one commit publishes both changes'
        events."""
        await dispatch_shipment(unit_of_work)

        assert len(published.events) == 2

    async def test_a_failure_after_the_inner_commit_undoes_both(
        self, unit_of_work: SqlAlchemyUnitOfWork, published: PublishedEvents
    ) -> None:
        """The inner commit only recorded intent, so when the outer handler raises nothing is
        published."""
        with pytest.raises(ShipmentRefusedError):
            await dispatch_shipment(unit_of_work, refuse=True)

        assert published.events == []

    async def test_the_inner_handler_alone_commits_its_own_change(
        self, unit_of_work: SqlAlchemyUnitOfWork, published: PublishedEvents
    ) -> None:
        event = await settle_invoice(unit_of_work)

        assert published.events == [event]


class TestPublishing:
    async def test_a_failing_publisher_undoes_the_commit(
        self, session_factory: async_sessionmaker[AsyncSession]
    ) -> None:
        """A publisher's error reaches the handler's caller, and the publishers after it never
        run."""
        published = PublishedEvents()

        async def refuse(unit_of_work: AbstractUnitOfWork, events: Sequence[Event]) -> None:
            raise ShipmentRefusedError

        unit_of_work = SqlAlchemyUnitOfWork(session_factory, publishers=[refuse, published])
        with pytest.raises(ShipmentRefusedError):
            await settle_invoice(unit_of_work)

        assert published.events == []

    async def test_with_no_publisher_a_commit_drops_its_events(
        self, session_factory: async_sessionmaker[AsyncSession]
    ) -> None:
        """With no publisher (a project without eventing) the commit succeeds and its events are
        gone."""
        unit_of_work = SqlAlchemyUnitOfWork(session_factory, publishers=())

        await settle_invoice(unit_of_work)

        assert unit_of_work.collected_events == []
