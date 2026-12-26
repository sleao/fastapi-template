"""Events declared for tests, outside any module: the envelope's, eventing's, the integration flows'."""

from __future__ import annotations

import sys
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from enum import StrEnum
from typing import ClassVar
from uuid import UUID

from api.shared.domain.events import Event


class Colour(StrEnum):
    RED = "red"
    BLUE = "blue"


@dataclass(frozen=True, slots=True, kw_only=True)
class ThingHappened(Event):
    name: ClassVar[str] = "tests.thing_happened"
    schema_version: ClassVar[int] = 2
    source: ClassVar[str] = "tests"

    thing_id: UUID
    amount: Decimal
    happened_at: datetime
    colour: Colour
    note: str | None = None
    tags: tuple[str, ...] = ()


@dataclass(frozen=True, slots=True, kw_only=True)
class FollowUpRecorded(Event):
    name: ClassVar[str] = "tests.follow_up_recorded"
    schema_version: ClassVar[int] = 1
    source: ClassVar[str] = "tests"

    thing_id: UUID


# Stand-ins for a ``billing`` module's events files, which the template doesn't
# ship. Both names resolve to this file, so an event that sets one as its
# ``__module__`` behaves exactly as if billing declared it: its ``source``, its
# visibility, the private-event check, and decoding its annotations.
BILLING_PUBLIC_EVENTS = "api.billing.domain.events.public"
BILLING_PRIVATE_EVENTS = "api.billing.domain.events._private"
for stand_in in (BILLING_PUBLIC_EVENTS, BILLING_PRIVATE_EVENTS):
    sys.modules.setdefault(stand_in, sys.modules[__name__])


@dataclass(frozen=True, slots=True, kw_only=True)
class InvoiceSettled(Event):
    """A public event of ``billing``: other modules may handle it."""

    __module__ = BILLING_PUBLIC_EVENTS
    name: ClassVar[str] = "billing.invoice_settled"
    schema_version: ClassVar[int] = 1

    invoice_id: UUID


@dataclass(frozen=True, slots=True, kw_only=True)
class InvoiceDrafted(Event):
    """A private event of ``billing``: only billing may handle it."""

    __module__ = BILLING_PRIVATE_EVENTS
    name: ClassVar[str] = "billing.invoice_drafted"
    schema_version: ClassVar[int] = 1

    invoice_id: UUID
