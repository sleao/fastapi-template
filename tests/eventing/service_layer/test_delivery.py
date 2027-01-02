"""Delivering one event to one consumer: once in effect, failures kept, dead letters left
for staff."""

from __future__ import annotations

import pytest

from api.eventing.domain.models import Attempt, DeliveryOutcome, FailureStatus
from api.eventing.service_layer.delivery import NewerSchemaVersionError
from api.shared.domain.errors import PermanentError
from tests.eventing.steps import LAST, SECOND, RecordThing
from tests.events import ThingHappened
from tests.factory import create_thing_happened


class TestInline:
    async def test_the_follow_up_it_records_carries_its_cause(self, given, when, then):
        given.an_inline_handler()
        delivery = given.a_delivery()

        await when.it_is_delivered(delivery)

        then.the_outcome_is(DeliveryOutcome.HANDLED)
        then.the_follow_up_is_caused_by(delivery)

    async def test_a_second_delivery_is_a_duplicate(self, given, when, then):
        given.an_inline_handler()
        delivery = given.a_delivery()
        await when.it_is_delivered(delivery)

        await when.it_is_delivered(delivery)

        then.the_outcome_is(DeliveryOutcome.DUPLICATE)
        then.the_handler_ran_times(1)

    async def test_a_failure_is_kept_for_a_retry(self, given, when, then):
        given.an_inline_handler(failing=1)
        delivery = given.a_delivery()

        with pytest.raises(RuntimeError):
            await when.it_is_delivered(delivery)

        then.the_failure_of(delivery).has_status(FailureStatus.RETRYING)
        then.no_event_was_published()

    async def test_the_retry_that_succeeds_recovers_it(self, given, when, then):
        given.an_inline_handler(failing=1)
        delivery = given.a_delivery()
        with pytest.raises(RuntimeError):
            await when.it_is_delivered(delivery)

        await when.it_is_delivered(delivery, attempt=SECOND)

        then.the_outcome_is(DeliveryOutcome.HANDLED)
        then.the_failure_of(delivery).has_status(FailureStatus.RECOVERED)

    async def test_the_last_attempt_is_dead_and_not_raised(self, given, when, then):
        given.an_inline_handler(failing=1)
        delivery = given.a_delivery()

        await when.it_is_delivered(delivery, attempt=LAST)

        then.the_outcome_is(DeliveryOutcome.DEAD)
        then.the_failure_of(delivery).has_status(FailureStatus.DEAD)

    async def test_a_permanent_error_is_dead_at_once(self, given, when, then):
        given.an_inline_handler(failing=1, error=PermanentError("never"))

        await when.it_is_delivered(given.a_delivery())

        then.the_outcome_is(DeliveryOutcome.DEAD)


class TestSchemaVersion:
    async def test_a_newer_version_is_retried(self, given, when):
        given.an_inline_handler()
        delivery = given.a_delivery(schema_version=ThingHappened.schema_version + 1)

        with pytest.raises(NewerSchemaVersionError):
            await when.it_is_delivered(delivery)

    async def test_the_previous_version_is_accepted(self, given, when, then):
        given.an_inline_handler()
        delivery = given.a_delivery(schema_version=ThingHappened.schema_version - 1)

        await when.it_is_delivered(delivery)

        then.the_outcome_is(DeliveryOutcome.HANDLED)

    async def test_an_older_version_is_dead_at_once(self, given, when, then):
        given.an_inline_handler()
        delivery = given.a_delivery(schema_version=ThingHappened.schema_version - 2)

        await when.it_is_delivered(delivery)

        then.the_outcome_is(DeliveryOutcome.DEAD)


class TestDeferred:
    async def test_runs_the_command_once(self, given, when, then):
        given.a_deferred_handler()
        event = create_thing_happened()
        delivery = given.a_delivery(event)
        await when.it_is_delivered(delivery)

        await when.it_is_delivered(delivery)

        then.the_outcome_is(DeliveryOutcome.DUPLICATE)
        then.the_handler_ran(RecordThing(event.thing_id))

    async def test_no_command_means_nothing_to_do(self, given, when, then):
        given.a_deferred_handler()

        await when.it_is_delivered(given.a_delivery(create_thing_happened(note=None)))

        then.the_outcome_is(DeliveryOutcome.HANDLED)
        then.the_handler_ran()

    async def test_a_failed_redelivery_is_dead_at_once(self, given, when, then):
        given.a_deferred_handler(failing=1)
        delivery = given.a_delivery(redelivery=True)

        await when.it_is_delivered(
            delivery, attempt=Attempt(number=1, max_attempts=3, redelivery=True)
        )

        then.the_outcome_is(DeliveryOutcome.DEAD)
