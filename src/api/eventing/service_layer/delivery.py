"""One event delivered to one consumer's handler, whatever transport brought it.

Delivery is at least once and in no order, so eventing makes a handler's effect
happen once where it can: an inline handler's work and its processed record
commit together, and a delivery already processed is a duplicate. A failure is
kept in ``eventing_failures``; this raises for the transport to retry it, until
the last attempt, when it is dead and left for staff.
"""

from __future__ import annotations

import logging

from api.eventing.adapters.serialization import UndecodableEventError, to_event
from api.eventing.domain.models import (
    Attempt,
    DeliveryOutcome,
    EventDelivery,
    EventFailure,
    FailureCause,
)
from api.eventing.service_layer.subscriptions import SubscriptionCatalog
from api.shared.domain.errors import PermanentError
from api.shared.domain.events import Event
from api.shared.domain.request_context import recording_context
from api.shared.infrastructure.subscriptions import (
    DeferredSubscription,
    InlineSubscription,
    Subscription,
)
from api.shared.infrastructure.unit_of_work import AbstractUnitOfWork

logger = logging.getLogger(__name__)


class NewerSchemaVersionError(Exception):
    """A producer on a newer release sent it: retried until this process catches up."""


async def deliver_event(
    delivery: EventDelivery,
    attempt: Attempt,
    catalog: SubscriptionCatalog,
    unit_of_work: AbstractUnitOfWork,
) -> DeliveryOutcome:
    try:
        subscription, event = _resolve(delivery, catalog)
        with recording_context(correlation_id=event.correlation_id, causation_id=event.event_id):
            return await _run(subscription, event, unit_of_work)
    except Exception as error:
        cause = _cause(error)
        await _record_failure(delivery, cause, attempt, unit_of_work)
        if cause.permanent or attempt.is_last:
            logger.exception(
                "eventing.dead consumer=%s event=%s event_id=%s",
                delivery.consumer,
                delivery.message.name,
                delivery.message.event_id,
            )
            return DeliveryOutcome.DEAD
        raise


def _resolve(delivery: EventDelivery, catalog: SubscriptionCatalog) -> tuple[Subscription, Event]:
    message = delivery.message
    subscription = catalog.find(delivery.consumer, message.name)
    if subscription is None:
        raise UndecodableEventError(f"{delivery.consumer} has no handler for {message.name}")
    current = subscription.event_type.schema_version
    if message.schema_version > current:
        raise NewerSchemaVersionError(f"{message.name} v{message.schema_version} > v{current}")
    if message.schema_version < current - 1:
        raise UndecodableEventError(f"{message.name} v{message.schema_version} is retired")
    return subscription, to_event(subscription.event_type, message)


async def _run(
    subscription: Subscription, event: Event, unit_of_work: AbstractUnitOfWork
) -> DeliveryOutcome:
    if isinstance(subscription, InlineSubscription):
        return await _run_inline(subscription, event, unit_of_work)
    if isinstance(subscription, DeferredSubscription):
        return await _run_deferred(subscription, event, unit_of_work)
    raise TypeError(f"unknown subscription kind: {type(subscription).__name__}")


async def _run_inline(
    subscription: InlineSubscription, event: Event, unit_of_work: AbstractUnitOfWork
) -> DeliveryOutcome:
    async with unit_of_work:
        if not await unit_of_work.eventing_processed.claim(event.event_id, subscription.consumer):
            return DeliveryOutcome.DUPLICATE
        await subscription.handler(event, unit_of_work)
        await _recover(event, subscription.consumer, unit_of_work)
        await unit_of_work.commit()
    return DeliveryOutcome.HANDLED


async def _run_deferred(
    subscription: DeferredSubscription, event: Event, unit_of_work: AbstractUnitOfWork
) -> DeliveryOutcome:
    # The command's work commits apart from the processed record, or happens
    # outside Postgres: a crash in between runs it again, so it must be safe to.
    async with unit_of_work:
        if await unit_of_work.eventing_processed.exists(event.event_id, subscription.consumer):
            return DeliveryOutcome.DUPLICATE
    command = subscription.handler(event)
    if command is not None:
        await subscription.runs(command, unit_of_work)
    async with unit_of_work:
        if not await unit_of_work.eventing_processed.claim(event.event_id, subscription.consumer):
            return DeliveryOutcome.DUPLICATE
        await _recover(event, subscription.consumer, unit_of_work)
        await unit_of_work.commit()
    return DeliveryOutcome.HANDLED


async def _recover(event: Event, consumer: str, unit_of_work: AbstractUnitOfWork) -> None:
    failure = await unit_of_work.eventing_failures.get_for(event.event_id, consumer)
    if failure is not None:
        failure.recover()


async def _record_failure(
    delivery: EventDelivery,
    cause: FailureCause,
    attempt: Attempt,
    unit_of_work: AbstractUnitOfWork,
) -> None:
    async with unit_of_work:
        failures = unit_of_work.eventing_failures
        failure = await failures.get_for(delivery.message.event_id, delivery.consumer)
        if failure is None:
            failure = EventFailure.of(delivery)
            await failures.add(failure)
        failure.record(cause, attempt)
        await unit_of_work.commit()


def _cause(error: Exception) -> FailureCause:
    return FailureCause(
        error_type=type(error).__name__,
        description=str(error) or type(error).__name__,
        permanent=isinstance(error, PermanentError | UndecodableEventError),
    )
