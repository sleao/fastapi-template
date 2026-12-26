"""Eventing's end of the unit of work's commit: its events into the outbox."""

from __future__ import annotations

from collections.abc import Sequence

from api.shared.domain.events import Event
from api.shared.infrastructure.unit_of_work import AbstractUnitOfWork


async def record_in_outbox(unit_of_work: AbstractUnitOfWork, events: Sequence[Event]) -> None:
    """An ``EventPublisher``: the commit's events, written in its own transaction.

    The unit of work calls it while it commits, so it neither opens nor commits
    the unit of work. The relay picks the rows up once the commit lands.
    """
    await unit_of_work.eventing_outbox.add(events)
