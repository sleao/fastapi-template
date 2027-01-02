"""``/eventing/failures`` over HTTP."""

from __future__ import annotations

from api.eventing.domain.models import FailureStatus


class TestListingFailures:
    async def test_the_dead_letters_are_listed(self, given, when, then):
        dead_letter = given.a_dead_letter()
        given.a_failure_still_retrying()

        await when.the_failures_are_listed(status="dead")

        then.the_listed_failures_are(dead_letter)


class TestRedelivering:
    async def test_it_is_sent_again(self, given, when, then):
        dead_letter = given.a_dead_letter()

        await when.the_failure_is_redelivered(dead_letter)

        then.the_response_is(200).with_body(status="redelivering")
        then.it_was_sent_to(dead_letter.consumer, redelivery=True)

    async def test_a_settled_failure_is_a_conflict(self, given, when, then):
        dead_letter = given.a_dead_letter()
        await when.the_failure_is_discarded(dead_letter, reason="by hand")

        await when.the_failure_is_redelivered(dead_letter)

        then.the_response_is(409)


class TestDiscarding:
    async def test_it_needs_a_reason(self, given, when, then):
        dead_letter = given.a_dead_letter()

        await when.the_failure_is_discarded(dead_letter, reason="")

        then.the_response_is(422)
        then.the_failure(dead_letter).has_status(FailureStatus.DEAD)
