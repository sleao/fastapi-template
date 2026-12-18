"""Every module's event handlers, gathered for eventing.

Adding a module = add its ``events`` here; ``tests/architecture`` checks it.
"""

from __future__ import annotations

from api.catalog.entrypoints.event_handlers import events as catalog_events
from api.eventing.service_layer.subscriptions import SubscriptionCatalog
from api.ordering.entrypoints.event_handlers import events as ordering_events

EVENT_HANDLERS = (catalog_events, ordering_events)


def build_subscription_catalog() -> SubscriptionCatalog:
    return SubscriptionCatalog(EVENT_HANDLERS)
