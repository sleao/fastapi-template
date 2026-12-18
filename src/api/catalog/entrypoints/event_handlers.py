"""Catalog's event handlers: none yet, as catalog only records events.

Subscribe with ``@events.handle(SomeEvent)``; the composition root collects
``events`` (``api.entrypoints.eventing``).
"""

from __future__ import annotations

from api.shared.infrastructure.subscriptions import EventHandlers

events = EventHandlers(consumer="catalog")
