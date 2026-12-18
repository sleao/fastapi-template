"""What staff do with a dead letter: send it to its consumer again, or discard it."""

from __future__ import annotations

from uuid import UUID

from api.eventing.adapters.transport import EventTransport
from api.eventing.domain.commands import DiscardFailure, RedeliverFailure
from api.eventing.domain.errors import EventFailureNotFoundError
from api.eventing.domain.models import EventFailure
from api.shared.infrastructure.unit_of_work import AbstractUnitOfWork


async def redeliver_failure(
    command: RedeliverFailure, unit_of_work: AbstractUnitOfWork, transport: EventTransport
) -> EventFailure:
    """Only to the failed consumer; if it fails again it is dead at once, so staff learn now."""
    async with unit_of_work:
        failure = await _get(command.failure_id, unit_of_work)
        failure.start_redelivery()
        await transport.publish([failure.delivery])
        await unit_of_work.commit()
        return failure


async def discard_failure(
    command: DiscardFailure, unit_of_work: AbstractUnitOfWork
) -> EventFailure:
    """Settled with no handling: marked processed, so a late delivery is a duplicate."""
    async with unit_of_work:
        failure = await _get(command.failure_id, unit_of_work)
        failure.discard(command.reason)
        await unit_of_work.eventing_processed.claim(failure.event_id, failure.consumer)
        await unit_of_work.commit()
        return failure


async def _get(failure_id: UUID, unit_of_work: AbstractUnitOfWork) -> EventFailure:
    failure = await unit_of_work.eventing_failures.get(failure_id)
    if failure is None:
        raise EventFailureNotFoundError(failure_id)
    return failure
