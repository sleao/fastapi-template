"""Eventing's publisher: the outbox rows commit or roll back with the change.

The real ``SqlAlchemyUnitOfWork`` with the app's publishers, on in-memory
SQLite, under handlers composed the way a module's command calls another
module's façade handler. Each handler's change is an event, so the outbox shows
what the database kept.
"""

from __future__ import annotations

from uuid import uuid4

import pytest
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from api.eventing.adapters.orm import eventing_outbox
from api.entrypoints.unit_of_work import unit_of_work_factory
from api.shared.domain.events import Event
from api.shared.infrastructure.unit_of_work import AbstractUnitOfWork
from tests.events import InvoiceSettled
from tests.factory import create_thing_happened


class ShipmentRefusedError(Exception):
    pass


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


async def _outbox_size(session_factory: async_sessionmaker[AsyncSession]) -> int:
    async with session_factory() as session:
        return await session.scalar(select(func.count()).select_from(eventing_outbox))


class TestOutboxCommitsWithTheChange:
    async def test_both_changes_commit_together(
        self, session_factory: async_sessionmaker[AsyncSession]
    ) -> None:
        """GIVEN a command calling another's façade handler WHEN it completes
        THEN both changes are committed."""
        await dispatch_shipment(unit_of_work_factory(session_factory)())

        assert await _outbox_size(session_factory) == 2

    async def test_a_failure_after_the_inner_commit_undoes_both(
        self, session_factory: async_sessionmaker[AsyncSession]
    ) -> None:
        """GIVEN the inner handler committed WHEN the outer one then raises
        THEN neither change is kept: the inner commit only recorded intent."""
        with pytest.raises(ShipmentRefusedError):
            await dispatch_shipment(unit_of_work_factory(session_factory)(), refuse=True)

        assert await _outbox_size(session_factory) == 0

    async def test_the_inner_handler_alone_commits_its_own_change(
        self, session_factory: async_sessionmaker[AsyncSession]
    ) -> None:
        await settle_invoice(unit_of_work_factory(session_factory)())

        assert await _outbox_size(session_factory) == 1
