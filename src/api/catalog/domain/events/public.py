"""Catalog's public events: versioned contracts other modules handle.

A field may be added as optional; removing, renaming or retyping one, or
changing its meaning, is a new event (see ``docs/eventing.md``).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import ClassVar
from uuid import UUID

from api.shared.domain.events import Event


@dataclass(frozen=True, slots=True, kw_only=True)
class ProductDiscontinued(Event):
    name: ClassVar[str] = "catalog.product_discontinued"
    schema_version: ClassVar[int] = 1

    product_id: UUID
