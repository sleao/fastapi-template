"""The app's unit of work: one Postgres session, and where its commits' events go.

``EVENT_PUBLISHERS`` receive each commit's events inside its transaction
(``api.shared.infrastructure.unit_of_work.EventPublisher``). Every unit of work
the app opens, for a request or for a task, comes from ``unit_of_work_factory``,
so all of them publish the same way.
"""

from __future__ import annotations

from collections.abc import Callable

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

# [eventing-only]
from api.eventing.service_layer.outbox import record_in_outbox

# [/eventing-only]
from api.shared.infrastructure.unit_of_work import (
    AbstractUnitOfWork,
    EventPublisher,
    SqlAlchemyUnitOfWork,
)

EVENT_PUBLISHERS: tuple[EventPublisher, ...] = (
    # Without eventing there are none: nothing subscribes, so a commit drops its events.
    # [eventing-only]
    record_in_outbox,  # into eventing's outbox, delivered after the commit
    # [/eventing-only]
)


def unit_of_work_factory(
    sessionmaker: "async_sessionmaker[AsyncSession]",
) -> Callable[[], AbstractUnitOfWork]:
    def build_unit_of_work() -> AbstractUnitOfWork:
        return SqlAlchemyUnitOfWork(sessionmaker, publishers=EVENT_PUBLISHERS)

    return build_unit_of_work
