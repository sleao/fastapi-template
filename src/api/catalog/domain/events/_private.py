"""Catalog's private events: only catalog may handle them, so they change freely.

One becomes public, moved to ``public.py``, in the change that adds its first
handler in another module.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import ClassVar
from uuid import UUID

from api.shared.domain.events import Event


@dataclass(frozen=True, slots=True, kw_only=True)
class ProductCreated(Event):
    name: ClassVar[str] = "catalog.product_created"
    schema_version: ClassVar[int] = 1

    product_id: UUID
    sku: str
