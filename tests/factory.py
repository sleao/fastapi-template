"""Domain-object factories for tests.

Build domain entities with sensible defaults so tests state only what matters.
Add new factories here as modules grow.
"""

from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal
from uuid import UUID, uuid4

from api.catalog.domain.enums import ProductStatus
from api.catalog.domain.models import Product
from api.eventing.adapters.serialization import to_message
from api.eventing.domain.models import EventDelivery
from api.ordering.domain.enums import OrderStatus
from api.ordering.domain.models import Order
from api.shared.domain.events import Event
from api.shared.entrypoints.schemas import UserIdentity
from tests.eventing.events import Colour, ThingHappened


def create_product(
    *,
    name: str = "Widget",
    sku: str = "SKU-1",
    price_cents: int = 1999,
    status: ProductStatus = ProductStatus.ACTIVE,
    description: str | None = None,
) -> Product:
    return Product(
        name=name,
        sku=sku,
        price_cents=price_cents,
        status=status,
        description=description,
    )


def create_order(
    *,
    customer_id: UUID | None = None,
    product_id: UUID | None = None,
    quantity: int = 1,
    unit_price_cents: int = 1999,
    status: OrderStatus = OrderStatus.PLACED,
) -> Order:
    return Order(
        customer_id=customer_id or uuid4(),
        product_id=product_id or uuid4(),
        quantity=quantity,
        unit_price_cents=unit_price_cents,
        status=status,
    )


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


def create_delivery(
    event: Event | None = None, *, consumer: str = "tests", redelivery: bool = False
) -> EventDelivery:
    return EventDelivery(consumer, to_message(event or create_thing_happened()), redelivery)
