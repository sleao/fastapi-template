"""Events on procrastinate: one ``eventing.deliver`` job per consumer and event."""

from __future__ import annotations

from collections.abc import Sequence

from procrastinate import App

from api.eventing.adapters.transport import EventTransport
from api.eventing.domain.models import EventDelivery

DELIVER_TASK = "eventing.deliver"
RELAY_TASK = "eventing.relay"
EVENTING_QUEUE = "eventing"


class ProcrastinateTransport(EventTransport):
    def __init__(self, task_app: App) -> None:
        self._task_app = task_app

    async def publish(self, deliveries: Sequence[EventDelivery]) -> None:
        if not deliveries:
            return
        deferrer = self._task_app.configure_task(DELIVER_TASK, queue=EVENTING_QUEUE)
        await deferrer.batch_defer_async(*(_job_arguments(delivery) for delivery in deliveries))


def _job_arguments(delivery: EventDelivery) -> dict[str, object]:
    return {
        "consumer": delivery.consumer,
        "message": delivery.message.to_json(),
        "redelivery": delivery.redelivery,
    }
