"""Every module's subscriptions, by event name and consumer."""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Iterable

from api.shared.infrastructure.subscriptions import EventHandlers, Subscription


class SubscriptionCatalog:
    def __init__(self, handlers: Iterable[EventHandlers]) -> None:
        self._by_event: dict[str, dict[str, Subscription]] = defaultdict(dict)
        event_types: dict[str, type] = {}
        for module_handlers in handlers:
            for subscription in module_handlers.subscriptions:
                event_name = subscription.event_type.name
                known = event_types.setdefault(event_name, subscription.event_type)
                if known is not subscription.event_type:
                    raise TypeError(f"two event classes are named {event_name!r}")
                self._by_event[event_name][subscription.consumer] = subscription

    @property
    def subscriptions(self) -> list[Subscription]:
        return [
            subscription
            for by_consumer in self._by_event.values()
            for subscription in by_consumer.values()
        ]

    def consumers_of(self, event_name: str) -> list[str]:
        return sorted(self._by_event.get(event_name, {}))

    def find(self, consumer: str, event_name: str) -> Subscription | None:
        return self._by_event.get(event_name, {}).get(consumer)
