"""Delivering one event to one consumer: once in effect, failures kept, dead letters left
for staff."""

from __future__ import annotations

from dataclasses import dataclass
from uuid import UUID

import pytest

from api.eventing.domain.models import Attempt, DeliveryOutcome, FailureStatus
from api.eventing.service_layer.delivery import NewerSchemaVersionError, deliver_event
from api.eventing.service_layer.subscriptions import SubscriptionCatalog
from api.shared.domain.errors import PermanentError
from api.shared.infrastructure.subscriptions import EventHandlers
from tests.eventing.events import FollowUpRecorded, ThingHappened
from tests.factory import create_delivery, create_thing_happened
from tests.fakes import FakeUnitOfWork

FIRST = Attempt(number=1, max_attempts=3)
LAST = Attempt(number=3, max_attempts=3)


@dataclass(frozen=True, slots=True)
class RecordThing:
    thing_id: UUID


class Recorder:
    """Handlers that record their calls, and fail while ``failures`` is above zero."""

    def __init__(self, *, failures: int = 0, error: Exception | None = None) -> None:
        self.calls: list[object] = []
        self.failures = failures
        self.error = error or RuntimeError("handler failed")

    async def inline(self, event: ThingHappened, unit_of_work: FakeUnitOfWork) -> None:
        self.calls.append(event)
        if self.failures:
            self.failures -= 1
            raise self.error
        unit_of_work.collected_events.append(FollowUpRecorded(thing_id=event.thing_id))
        await unit_of_work.commit()

    def deferred(self, event: ThingHappened) -> RecordThing | None:
        return RecordThing(event.thing_id) if event.note else None

    async def run(self, command: RecordThing, unit_of_work: FakeUnitOfWork) -> None:
        self.calls.append(command)
        if self.failures:
            self.failures -= 1
            raise self.error


def _catalog(recorder: Recorder, *, deferred: bool = False) -> SubscriptionCatalog:
    events = EventHandlers(consumer="tests")
    if deferred:
        events.handle(ThingHappened, deferred=True, runs=recorder.run)(recorder.deferred)
    else:
        events.handle(ThingHappened)(recorder.inline)
    return SubscriptionCatalog([events])


class TestInline:
    async def test_handles_and_records_the_follow_up_with_its_cause(self) -> None:
        """GIVEN an inline handler that records an event WHEN delivered THEN it is handled,
        and the follow-up carries the delivered event as its cause."""
        recorder, unit_of_work = Recorder(), FakeUnitOfWork()
        delivery = create_delivery()

        outcome = await deliver_event(delivery, FIRST, _catalog(recorder), unit_of_work)

        assert outcome is DeliveryOutcome.HANDLED
        [follow_up] = unit_of_work.eventing_outbox.events
        assert follow_up.causation_id == delivery.message.event_id
        assert follow_up.correlation_id == delivery.message.correlation_id

    async def test_a_second_delivery_is_a_duplicate(self) -> None:
        recorder, unit_of_work = Recorder(), FakeUnitOfWork()
        delivery = create_delivery()
        catalog = _catalog(recorder)

        await deliver_event(delivery, FIRST, catalog, unit_of_work)
        outcome = await deliver_event(delivery, FIRST, catalog, unit_of_work)

        assert outcome is DeliveryOutcome.DUPLICATE
        assert len(recorder.calls) == 1

    async def test_a_failure_is_kept_retried_and_recovered(self) -> None:
        """GIVEN a handler failing once WHEN delivered twice THEN the first raises for a retry,
        its failure is kept, and the second handles it and recovers the failure."""
        recorder, unit_of_work = Recorder(failures=1), FakeUnitOfWork()
        delivery = create_delivery()
        catalog = _catalog(recorder)

        with pytest.raises(RuntimeError):
            await deliver_event(delivery, FIRST, catalog, unit_of_work)
        [failure] = unit_of_work.eventing_failures.failures
        assert failure.status is FailureStatus.RETRYING
        assert unit_of_work.eventing_outbox.events == []

        outcome = await deliver_event(
            delivery, Attempt(number=2, max_attempts=3), catalog, unit_of_work
        )

        assert outcome is DeliveryOutcome.HANDLED
        assert failure.status is FailureStatus.RECOVERED

    async def test_the_last_attempt_is_dead_and_not_raised(self) -> None:
        recorder, unit_of_work = Recorder(failures=1), FakeUnitOfWork()

        outcome = await deliver_event(create_delivery(), LAST, _catalog(recorder), unit_of_work)

        assert outcome is DeliveryOutcome.DEAD
        assert unit_of_work.eventing_failures.failures[0].status is FailureStatus.DEAD

    async def test_a_permanent_error_is_dead_at_once(self) -> None:
        recorder = Recorder(failures=1, error=PermanentError("never"))
        unit_of_work = FakeUnitOfWork()

        outcome = await deliver_event(create_delivery(), FIRST, _catalog(recorder), unit_of_work)

        assert outcome is DeliveryOutcome.DEAD


class TestSchemaVersion:
    async def test_a_newer_version_is_retried(self) -> None:
        """GIVEN a producer on a newer release WHEN delivered THEN it raises for a retry."""
        delivery = _with_version(create_delivery(), ThingHappened.schema_version + 1)

        with pytest.raises(NewerSchemaVersionError):
            await deliver_event(delivery, FIRST, _catalog(Recorder()), FakeUnitOfWork())

    async def test_the_previous_version_is_accepted(self) -> None:
        delivery = _with_version(create_delivery(), ThingHappened.schema_version - 1)

        outcome = await deliver_event(delivery, FIRST, _catalog(Recorder()), FakeUnitOfWork())

        assert outcome is DeliveryOutcome.HANDLED

    async def test_an_older_version_is_dead_at_once(self) -> None:
        delivery = _with_version(create_delivery(), ThingHappened.schema_version - 2)

        outcome = await deliver_event(delivery, FIRST, _catalog(Recorder()), FakeUnitOfWork())

        assert outcome is DeliveryOutcome.DEAD


class TestDeferred:
    async def test_runs_the_command_once(self) -> None:
        recorder, unit_of_work = Recorder(), FakeUnitOfWork()
        event = create_thing_happened()
        delivery = create_delivery(event)
        catalog = _catalog(recorder, deferred=True)

        first = await deliver_event(delivery, FIRST, catalog, unit_of_work)
        second = await deliver_event(delivery, FIRST, catalog, unit_of_work)

        assert (first, second) == (DeliveryOutcome.HANDLED, DeliveryOutcome.DUPLICATE)
        assert recorder.calls == [RecordThing(event.thing_id)]

    async def test_no_command_means_nothing_to_do(self) -> None:
        recorder = Recorder()
        delivery = create_delivery(create_thing_happened(note=None))

        outcome = await deliver_event(
            delivery, FIRST, _catalog(recorder, deferred=True), FakeUnitOfWork()
        )

        assert outcome is DeliveryOutcome.HANDLED
        assert recorder.calls == []

    async def test_a_failed_redelivery_is_dead_at_once(self) -> None:
        recorder, unit_of_work = Recorder(failures=1), FakeUnitOfWork()
        delivery = create_delivery(redelivery=True)

        outcome = await deliver_event(
            delivery,
            Attempt(number=1, max_attempts=3, redelivery=True),
            _catalog(recorder, deferred=True),
            unit_of_work,
        )

        assert outcome is DeliveryOutcome.DEAD


def _with_version(delivery, version: int):
    message = type(delivery.message).from_json(
        {**delivery.message.to_json(), "schema_version": version}
    )
    return type(delivery)(delivery.consumer, message, delivery.redelivery)
