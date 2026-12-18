"""Ordering's private events: only ordering may handle them."""

from __future__ import annotations

from dataclasses import dataclass
from typing import ClassVar
from uuid import UUID

from api.shared.domain.events import Event


@dataclass(frozen=True, slots=True, kw_only=True)
class OrderPlaced(Event):
    name: ClassVar[str] = "ordering.order_placed"
    schema_version: ClassVar[int] = 1

    order_id: UUID
    customer_id: UUID
    product_id: UUID
    total_cents: int
