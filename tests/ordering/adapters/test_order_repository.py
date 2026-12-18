"""Order repository against in-memory SQLite."""

from __future__ import annotations

from api.ordering.adapters.repositories import SqlAlchemyOrderRepository
from api.ordering.domain.enums import OrderStatus
from tests.factory import create_order


class TestSqlAlchemyOrderRepository:
    async def test_status_reads_back_as_the_enum(self, db_session) -> None:
        """GIVEN a stored order WHEN it is read from the database THEN its status is an
        OrderStatus, so `Order.cancel()` sees a placed order as placed."""
        repository = SqlAlchemyOrderRepository(db_session)
        order = await repository.add(create_order())
        db_session.expunge_all()

        fetched = await repository.get_by_id(order.id)

        assert fetched is not None
        assert fetched.status is OrderStatus.PLACED
