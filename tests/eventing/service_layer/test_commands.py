"""Staff on a dead letter: redeliver it to its consumer, or discard it."""

from __future__ import annotations

from api.eventing.domain.errors import EventFailureNotFoundError, NotADeadLetterError
from api.eventing.domain.models import FailureStatus


class TestRedelivering:
    async def test_it_is_sent_again_to_its_consumer_only(self, given, when, then):
        failure = given.a_dead_letter()

        await when.the_failure_is_redelivered(failure)

        then.the_failure(failure).has_status(FailureStatus.REDELIVERING)
        then.it_was_sent_to(failure.consumer, redelivery=True)

    async def test_a_failure_still_retrying_is_refused(self, given, when, then):
        failure = given.a_failure_still_retrying()

        await when.the_failure_is_redelivered(failure)

        then.it_fails_with(NotADeadLetterError)
        then.it_was_sent_to()

    async def test_an_unknown_failure_is_not_found(self, given, when, then):
        await when.the_failure_is_redelivered(given.an_unknown_failure())

        then.it_fails_with(EventFailureNotFoundError)


class TestDiscarding:
    async def test_a_late_delivery_is_then_a_duplicate(self, given, when, then):
        failure = given.a_dead_letter()

        await when.the_failure_is_discarded(failure, reason="fixed by hand")

        then.the_failure(failure).has_status(FailureStatus.DISCARDED).counts_as_processed()
