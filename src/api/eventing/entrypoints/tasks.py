"""Eventing's procrastinate tasks: the relay, every two seconds, and each delivery.

Procrastinate tasks are module-level functions, so what they run against (the
unit of work factory, every module's subscriptions, the transport) is bound
once by the process that runs the worker: the API's lifespan or
``api.entrypoints.worker``.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from procrastinate import JobContext, RetryStrategy

from api.eventing.adapters.procrastinate_transport import (
    DELIVER_TASK,
    EVENTING_QUEUE,
    RELAY_TASK,
)
from api.eventing.adapters.transport import EventTransport
from api.eventing.domain.models import Attempt, DeliveryOutcome, EventDelivery, OutboxMessage
from api.eventing.service_layer.delivery import deliver_event
from api.eventing.service_layer.relay import relay_outbox
from api.eventing.service_layer.subscriptions import SubscriptionCatalog
from api.eventing.settings import EventingSettings
from api.shared.infrastructure.tasks import task_app
from api.shared.infrastructure.unit_of_work import AbstractUnitOfWork

_settings = EventingSettings()


@dataclass(frozen=True, slots=True)
class EventingRuntime:
    unit_of_work_factory: Callable[[], AbstractUnitOfWork]
    catalog: SubscriptionCatalog
    transport: EventTransport
    relay_batch_size: int = _settings.relay_batch_size


_runtime: EventingRuntime | None = None


def bind_runtime(runtime: EventingRuntime) -> None:
    global _runtime
    _runtime = runtime


def _bound() -> EventingRuntime:
    if _runtime is None:
        raise RuntimeError("eventing runtime not bound: call bind_runtime() before the worker")
    return _runtime


@task_app.task(
    name=DELIVER_TASK,
    queue=EVENTING_QUEUE,
    pass_context=True,
    retry=RetryStrategy(max_attempts=_settings.max_retries, exponential_wait=2),
)
async def deliver(
    context: JobContext, consumer: str, message: dict[str, Any], redelivery: bool = False
) -> DeliveryOutcome:
    runtime = _bound()
    previous_attempts = context.job.attempts if context.job else 0
    attempt = Attempt(
        number=previous_attempts + 1,
        max_attempts=_settings.max_retries + 1,
        redelivery=redelivery,
    )
    delivery = EventDelivery(consumer, OutboxMessage.from_json(message), redelivery)
    return await deliver_event(delivery, attempt, runtime.catalog, runtime.unit_of_work_factory())


@task_app.periodic(cron="* * * * * */2", periodic_id=RELAY_TASK)
@task_app.task(name=RELAY_TASK, queue=EVENTING_QUEUE, queueing_lock=RELAY_TASK)
async def relay(timestamp: int) -> int:
    runtime = _bound()
    return await relay_outbox(
        runtime.unit_of_work_factory(),
        runtime.transport,
        runtime.catalog,
        batch_size=runtime.relay_batch_size,
    )
