"""Eventing repositories against in-memory SQLite."""

from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession

from api.eventing.adapters.repositories import (
    SqlAlchemyFailureRepository,
    SqlAlchemyOutboxRepository,
    SqlAlchemyProcessedRepository,
)
from api.eventing.domain.models import Attempt, EventFailure, FailureCause, FailureStatus
from tests.factory import create_delivery, create_thing_happened


class TestOutbox:
    async def test_claims_the_oldest_and_deletes_what_it_relayed(
        self, db_session: AsyncSession
    ) -> None:
        repository = SqlAlchemyOutboxRepository(db_session)
        first, second = create_thing_happened(), create_thing_happened()
        await repository.add([first, second])

        claimed = await repository.claim(limit=1)
        await repository.delete([message.event_id for message in claimed])
        remaining = await repository.claim(limit=10)

        assert [message.event_id for message in claimed] == [first.event_id]
        assert [message.event_id for message in remaining] == [second.event_id]
        assert remaining[0].payload["amount"] == "12.50"


class TestProcessed:
    async def test_a_second_claim_of_the_same_pair_is_refused(
        self, db_session: AsyncSession
    ) -> None:
        repository = SqlAlchemyProcessedRepository(db_session)
        event = create_thing_happened()

        assert await repository.claim(event.event_id, "shipping") is True
        assert await repository.claim(event.event_id, "shipping") is False
        assert await repository.claim(event.event_id, "billing") is True
        assert await repository.exists(event.event_id, "shipping") is True


class TestFailures:
    async def test_a_failure_reads_back_with_its_status(self, db_session: AsyncSession) -> None:
        repository = SqlAlchemyFailureRepository(db_session)
        failure = EventFailure.of(create_delivery())
        failure.record(
            FailureCause(error_type="RuntimeError", description="boom"),
            Attempt(number=1, max_attempts=1),
        )
        await repository.add(failure)
        db_session.expunge_all()

        loaded = await repository.get_for(failure.event_id, failure.consumer)
        dead, total = await repository.list_page(status=FailureStatus.DEAD, limit=10, offset=0)

        assert loaded is not None
        assert loaded.status is FailureStatus.DEAD
        assert loaded.status.awaits_staff
        assert [row.id for row in dead] == [failure.id]
        assert total == 1
