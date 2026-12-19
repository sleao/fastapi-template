"""Every module's event handlers, gathered for eventing.

``just new-module`` adds a module's ``events`` here; ``tests/architecture`` checks it.
"""

from __future__ import annotations

from api.eventing.service_layer.subscriptions import SubscriptionCatalog
from api.shared.infrastructure.subscriptions import EventHandlers

EVENT_HANDLERS: tuple[EventHandlers, ...] = (
    # [new-module:event-handlers]
)


def build_subscription_catalog() -> SubscriptionCatalog:
    return SubscriptionCatalog(EVENT_HANDLERS)
