"""The port events leave the outbox through.

The relay hands each committed event to the transport once per consumer, and
the transport brings it back to ``deliver_event`` in a process that runs
handlers. Swapping procrastinate for Pub/Sub, say, is a new implementation of
this port plus an entrypoint calling ``deliver_event``; no module changes.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Sequence

from api.eventing.domain.models import EventDelivery


class EventTransport(ABC):
    @abstractmethod
    async def publish(self, deliveries: Sequence[EventDelivery]) -> None:
        """Hand over every delivery or raise: the outbox keeps its rows until this returns."""
