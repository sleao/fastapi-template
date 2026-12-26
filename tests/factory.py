"""Domain-object factories for tests.

Build domain entities with sensible defaults so tests state only what matters.
Add new factories here as modules grow.
"""

from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal
from uuid import uuid4

# [eventing-only]
from api.eventing.adapters.serialization import to_message
from api.eventing.domain.models import EventDelivery
from api.shared.domain.events import Event

# [/eventing-only]
from api.shared.entrypoints.schemas import UserIdentity
from tests.events import Colour, ThingHappened


# [new-module:factories]


def create_user_identity(*, email: str = "user@example.com") -> UserIdentity:
    return UserIdentity(id=uuid4(), email=email)


def create_thing_happened(**overrides: object) -> ThingHappened:
    fields: dict[str, object] = {
        "thing_id": uuid4(),
        "amount": Decimal("12.50"),
        "happened_at": datetime(2026, 12, 18, 9, 30, tzinfo=timezone.utc),
        "colour": Colour.BLUE,
        "note": "first",
        "tags": ("a", "b"),
    }
    fields.update(overrides)
    return ThingHappened(**fields)  # type: ignore[arg-type]


# [eventing-only]


def create_delivery(
    event: Event | None = None, *, consumer: str = "tests", redelivery: bool = False
) -> EventDelivery:
    return EventDelivery(consumer, to_message(event or create_thing_happened()), redelivery)


# [/eventing-only]
