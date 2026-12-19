"""Handlers composed under one unit of work commit or roll back as one.

This is how a module's command calls another module's façade handler: both
enter the same depth-counted unit of work, the inner ``commit()`` only records
intent, and the outermost block decides. It runs the real
``SqlAlchemyUnitOfWork`` on in-memory SQLite; each handler's change is an event,
which the commit writes to the outbox in the same transaction.
"""

from __future__ import annotations

from uuid import uuid4

import pytest
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from api.eventing.adapters.orm import eventing_outbox
from api.shared.domain.events import Event
from api.shared.infrastructure.unit_of_work import AbstractUnitOfWork, SqlAlchemyUnitOfWork
from tests.eventing.events import InvoiceSettled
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


class TestComposedHandlers:
    async def test_both_changes_commit_together(
        self, session_factory: async_sessionmaker[AsyncSession]
    ) -> None:
        """GIVEN a command calling another's façade handler WHEN it completes
        THEN both changes are committed."""
        await dispatch_shipment(SqlAlchemyUnitOfWork(session_factory))

        assert await _outbox_size(session_factory) == 2

    async def test_a_failure_after_the_inner_commit_undoes_both(
        self, session_factory: async_sessionmaker[AsyncSession]
    ) -> None:
        """GIVEN the inner handler committed WHEN the outer one then raises
        THEN neither change is kept: the inner commit only recorded intent."""
        with pytest.raises(ShipmentRefusedError):
            await dispatch_shipment(SqlAlchemyUnitOfWork(session_factory), refuse=True)

        assert await _outbox_size(session_factory) == 0

    async def test_the_inner_handler_alone_commits_its_own_change(
        self, session_factory: async_sessionmaker[AsyncSession]
    ) -> None:
        await settle_invoice(SqlAlchemyUnitOfWork(session_factory))

        assert await _outbox_size(session_factory) == 1
