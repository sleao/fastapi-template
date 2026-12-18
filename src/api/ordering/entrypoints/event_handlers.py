"""Ordering's event handlers: its reactions to catalog's public events.

An inline handler, ``(event, unit_of_work)``: its work commits together with
eventing's record that ordering handled the event.
"""

from __future__ import annotations

from api.catalog.domain.events.public import ProductDiscontinued
from api.ordering.service_layer.handlers import on_product_discontinued
from api.shared.infrastructure.subscriptions import EventHandlers

events = EventHandlers(consumer="ordering")

events.handle(ProductDiscontinued)(on_product_discontinued)
