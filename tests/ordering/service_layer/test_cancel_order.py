"""Service-layer tests for ordering's ``cancel_order``."""

from __future__ import annotations

from uuid import uuid4

import pytest

from api.ordering.domain.commands import CancelOrder
from api.ordering.domain.enums import OrderStatus
from api.ordering.domain.errors import OrderNotFoundError
from api.ordering.service_layer import commands
from api.shared.domain.errors import ConflictError
from tests.factory import create_order
from tests.fakes import FakeUnitOfWork


class TestCancelOrder:
    async def test_cancels_a_placed_order(self) -> None:
        """GIVEN a placed order WHEN cancel_order THEN it is cancelled and committed."""
        order = create_order()
        unit_of_work = FakeUnitOfWork(orders=[order])

        cancelled = await commands.cancel_order(CancelOrder(order_id=order.id), unit_of_work)

        assert cancelled.status is OrderStatus.CANCELLED
        assert unit_of_work.committed is True

    async def test_cancelling_twice_is_a_conflict(self) -> None:
        """GIVEN a cancelled order WHEN cancel_order THEN ConflictError."""
        order = create_order(status=OrderStatus.CANCELLED)
        unit_of_work = FakeUnitOfWork(orders=[order])

        with pytest.raises(ConflictError):
            await commands.cancel_order(CancelOrder(order_id=order.id), unit_of_work)

    async def test_unknown_order_is_not_found(self) -> None:
        """GIVEN no such order WHEN cancel_order THEN OrderNotFoundError."""
        with pytest.raises(OrderNotFoundError):
            await commands.cancel_order(CancelOrder(order_id=uuid4()), FakeUnitOfWork())
