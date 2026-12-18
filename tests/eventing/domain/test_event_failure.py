"""An event failure's life: retrying, dead, recovered, redelivered or discarded."""

from __future__ import annotations

import pytest

from api.eventing.domain.errors import DiscardReasonRequiredError, NotADeadLetterError
from api.eventing.domain.models import Attempt, EventFailure, FailureCause, FailureStatus
from tests.factory import create_delivery

_CAUSE = FailureCause(error_type="RuntimeError", description="boom")


def _failure() -> EventFailure:
    return EventFailure.of(create_delivery())


class TestRecord:
    def test_a_failure_with_attempts_left_is_retrying(self) -> None:
        failure = _failure()

        failure.record(_CAUSE, Attempt(number=1, max_attempts=3))

        assert failure.status is FailureStatus.RETRYING
        assert failure.attempts == 1
        assert failure.last_error == "boom"

    def test_the_last_attempt_is_dead(self) -> None:
        failure = _failure()

        failure.record(_CAUSE, Attempt(number=3, max_attempts=3))

        assert failure.status is FailureStatus.DEAD

    def test_a_permanent_cause_is_dead_at_once(self) -> None:
        failure = _failure()

        failure.record(
            FailureCause(error_type="X", description="never", permanent=True),
            Attempt(number=1, max_attempts=3),
        )

        assert failure.status is FailureStatus.DEAD

    def test_a_failed_redelivery_is_dead_at_once(self) -> None:
        failure = _failure()

        failure.record(_CAUSE, Attempt(number=1, max_attempts=3, redelivery=True))

        assert failure.status is FailureStatus.DEAD


class TestStaffActions:
    def test_redelivering_a_retrying_failure_is_refused(self) -> None:
        """GIVEN a failure still retrying WHEN staff redeliver it THEN NotADeadLetterError."""
        with pytest.raises(NotADeadLetterError):
            _failure().start_redelivery()

    def test_a_dead_letter_is_redelivered_as_a_redelivery(self) -> None:
        failure = _failure()
        failure.record(_CAUSE, Attempt(number=3, max_attempts=3))

        failure.start_redelivery()

        assert failure.status is FailureStatus.REDELIVERING
        assert failure.delivery.redelivery is True
        assert failure.delivery.message.event_id == failure.event_id

    def test_discarding_needs_a_reason(self) -> None:
        failure = _failure()
        failure.record(_CAUSE, Attempt(number=3, max_attempts=3))

        with pytest.raises(DiscardReasonRequiredError):
            failure.discard("  ")

        failure.discard("product was deleted by hand")
        assert failure.status is FailureStatus.DISCARDED
        assert failure.discard_reason == "product was deleted by hand"
