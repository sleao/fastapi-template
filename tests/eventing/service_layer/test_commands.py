"""Staff on a dead letter: redeliver it to its consumer, or discard it."""

from __future__ import annotations

from uuid import uuid4

import pytest

from api.eventing.domain.commands import DiscardFailure, RedeliverFailure
from api.eventing.domain.errors import EventFailureNotFoundError, NotADeadLetterError
from api.eventing.domain.models import Attempt, EventFailure, FailureCause, FailureStatus
from api.eventing.service_layer.commands import discard_failure, redeliver_failure
from tests.factory import create_delivery
from tests.fakes import FakeTransport, FakeUnitOfWork


def _dead_letter(unit_of_work: FakeUnitOfWork) -> EventFailure:
    failure = EventFailure.of(create_delivery())
    failure.record(
        FailureCause(error_type="X", description="boom"), Attempt(number=3, max_attempts=3)
    )
    unit_of_work.eventing_failures.failures.append(failure)
    return failure


class TestRedeliver:
    async def test_sends_it_again_to_its_consumer_only(self) -> None:
        unit_of_work, transport = FakeUnitOfWork(), FakeTransport()
        failure = _dead_letter(unit_of_work)

        await redeliver_failure(RedeliverFailure(failure_id=failure.id), unit_of_work, transport)

        assert failure.status is FailureStatus.REDELIVERING
        [delivery] = transport.published
        assert delivery.consumer == failure.consumer
        assert delivery.redelivery is True

    async def test_a_failure_still_retrying_is_refused(self) -> None:
        unit_of_work = FakeUnitOfWork()
        failure = EventFailure.of(create_delivery())
        unit_of_work.eventing_failures.failures.append(failure)

        with pytest.raises(NotADeadLetterError):
            await redeliver_failure(
                RedeliverFailure(failure_id=failure.id), unit_of_work, FakeTransport()
            )

    async def test_an_unknown_failure_is_not_found(self) -> None:
        with pytest.raises(EventFailureNotFoundError):
            await redeliver_failure(
                RedeliverFailure(failure_id=uuid4()), FakeUnitOfWork(), FakeTransport()
            )


class TestDiscard:
    async def test_marks_it_processed_so_a_late_delivery_is_a_duplicate(self) -> None:
        unit_of_work = FakeUnitOfWork()
        failure = _dead_letter(unit_of_work)

        await discard_failure(
            DiscardFailure(failure_id=failure.id, reason="fixed by hand"), unit_of_work
        )

        assert failure.status is FailureStatus.DISCARDED
        assert await unit_of_work.eventing_processed.exists(failure.event_id, failure.consumer)
