"""Eventing's test vocabulary: dead letters and staff, delivering, relaying.

Its scenario adds to the shared one what eventing's handlers take besides the
unit of work: the transport deliveries go out on, the modules' handlers, and a
``Recorder`` standing in for one module's handler.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, field
from typing import Any, Self
from uuid import UUID

from httpx import Response

from api.eventing.adapters.transport import EventTransport
from api.eventing.domain.commands import DiscardFailure, RedeliverFailure
from api.eventing.domain.models import (
    Attempt,
    DeliveryOutcome,
    EventDelivery,
    EventFailure,
    FailureCause,
    FailureStatus,
)
from api.eventing.service_layer.commands import discard_failure, redeliver_failure
from api.eventing.service_layer.delivery import deliver_event
from api.eventing.service_layer.relay import relay_outbox
from api.eventing.service_layer.subscriptions import SubscriptionCatalog
from api.shared.domain.events import Event
from api.shared.infrastructure.subscriptions import EventHandlers
from tests.events import FollowUpRecorded, ThingHappened
from tests.factory import create_delivery
from tests.fakes import FakeTransport, FakeUnitOfWork
from tests.steps import Given, HttpWhen, Scenario, Then, When

FIRST = Attempt(number=1, max_attempts=3)
SECOND = Attempt(number=2, max_attempts=3)
LAST = Attempt(number=3, max_attempts=3)

#: The consumer a ``Recorder`` handles events for.
CONSUMER = "tests"


@dataclass(frozen=True, slots=True)
class RecordThing:
    """The command a deferred ``Recorder`` handler runs."""

    thing_id: UUID


class Recorder:
    """A module's handler of ``ThingHappened``: records its calls, and fails while
    ``failures`` is above zero."""

    def __init__(self, *, failures: int = 0, error: Exception | None = None) -> None:
        self.calls: list[object] = []
        self.failures = failures
        self.error = error or RuntimeError("handler failed")

    async def inline(self, event: ThingHappened, unit_of_work: FakeUnitOfWork) -> None:
        self.calls.append(event)
        self._maybe_fail()
        unit_of_work.collected_events.append(FollowUpRecorded(thing_id=event.thing_id))
        await unit_of_work.commit()

    def deferred(self, event: ThingHappened) -> RecordThing | None:
        return RecordThing(event.thing_id) if event.note else None

    async def run(self, command: RecordThing, unit_of_work: FakeUnitOfWork) -> None:
        self.calls.append(command)
        self._maybe_fail()

    def _maybe_fail(self) -> None:
        if self.failures:
            self.failures -= 1
            raise self.error


class BrokenTransport(EventTransport):
    async def publish(self, deliveries: Sequence[EventDelivery]) -> None:
        raise ConnectionError("queue down")


async def _ignore(event: Event, unit_of_work: FakeUnitOfWork) -> None: ...


@dataclass
class EventingScenario(Scenario):
    transport: EventTransport = field(default_factory=FakeTransport)
    subscriptions: list[EventHandlers] = field(default_factory=list)
    recorder: Recorder = field(default_factory=Recorder)

    @property
    def catalog(self) -> SubscriptionCatalog:
        return SubscriptionCatalog(self.subscriptions)


class EventingSteps:
    _scenario: EventingScenario

    @property
    def _failures(self) -> list[EventFailure]:
        return self._scenario.unit_of_work.eventing_failures.failures


class EventingGiven(EventingSteps, Given):
    def a_dead_letter(self) -> EventFailure:
        failure = self.a_failure_still_retrying()
        failure.record(FailureCause(error_type="X", description="boom"), LAST)
        return failure

    def a_failure_still_retrying(self) -> EventFailure:
        failure = EventFailure.of(create_delivery())
        self._failures.append(failure)
        return failure

    def an_unknown_failure(self) -> EventFailure:
        return EventFailure.of(create_delivery())

    def an_inline_handler(self, *, failing: int = 0, error: Exception | None = None) -> None:
        """The recorder handles ``ThingHappened`` inline, failing its first ``failing`` calls."""
        self._scenario.recorder = Recorder(failures=failing, error=error)
        self._subscribe().handle(ThingHappened)(self._scenario.recorder.inline)

    def a_deferred_handler(self, *, failing: int = 0) -> None:
        """The recorder runs ``RecordThing`` for each ``ThingHappened`` with a note."""
        recorder = self._scenario.recorder = Recorder(failures=failing)
        self._subscribe().handle(ThingHappened, deferred=True, runs=recorder.run)(recorder.deferred)

    def consumers_of(self, event_type: type[Event], *consumers: str) -> None:
        for consumer in consumers:
            self._subscribe(consumer).handle(event_type)(_ignore)

    def a_delivery(
        self,
        event: Event | None = None,
        *,
        redelivery: bool = False,
        schema_version: int | None = None,
    ) -> EventDelivery:
        """``event`` (or a ``ThingHappened``) on its way to the recorder's consumer."""
        delivery = create_delivery(event, consumer=CONSUMER, redelivery=redelivery)
        if schema_version is None:
            return delivery
        message = type(delivery.message).from_json(
            {**delivery.message.to_json(), "schema_version": schema_version}
        )
        return EventDelivery(delivery.consumer, message, delivery.redelivery)

    def committed_events(self, *events: Event) -> None:
        """In the outbox, waiting for the relay."""
        self._scenario.unit_of_work.eventing_outbox.events.extend(events)

    def the_transport_is_down(self) -> None:
        self._scenario.transport = BrokenTransport()

    def _subscribe(self, consumer: str = CONSUMER) -> EventHandlers:
        events = EventHandlers(consumer=consumer)
        self._scenario.subscriptions.append(events)
        return events


class EventingWhen(EventingSteps, When):
    async def the_failure_is_redelivered(self, failure: EventFailure) -> None:
        command = RedeliverFailure(failure_id=failure.id)
        await self._capture(
            redeliver_failure(command, self._unit_of_work, self._scenario.transport)
        )

    async def the_failure_is_discarded(self, failure: EventFailure, *, reason: str) -> None:
        command = DiscardFailure(failure_id=failure.id, reason=reason)
        await self._capture(discard_failure(command, self._unit_of_work))

    async def it_is_delivered(
        self, delivery: EventDelivery, *, attempt: Attempt = FIRST
    ) -> DeliveryOutcome | None:
        return await self._capture(
            deliver_event(delivery, attempt, self._scenario.catalog, self._unit_of_work)
        )

    async def the_relay_runs(self, *, batch_size: int = 10) -> int | None:
        return await self._capture(
            relay_outbox(
                self._unit_of_work,
                self._scenario.transport,
                self._scenario.catalog,
                batch_size=batch_size,
            )
        )


class EventingHttpWhen(EventingSteps, HttpWhen):
    async def the_failures_are_listed(self, **params: Any) -> Response:
        return await self._request("GET", "/eventing/failures", params=params)

    async def the_failure_is_redelivered(self, failure: EventFailure) -> Response:
        return await self._request("POST", f"/eventing/failures/{failure.id}/redeliver")

    async def the_failure_is_discarded(self, failure: EventFailure, *, reason: str) -> Response:
        return await self._request(
            "POST", f"/eventing/failures/{failure.id}/discard", json={"reason": reason}
        )


class EventingThen(EventingSteps, Then):
    def the_failure(self, failure: EventFailure) -> FailureAssertion:
        return FailureAssertion(failure, self._scenario.unit_of_work)

    def the_failure_of(self, delivery: EventDelivery) -> FailureAssertion:
        """The one failure kept for ``delivery``'s event and consumer."""
        kept = [
            failure
            for failure in self._failures
            if failure.event_id == delivery.message.event_id
            and failure.consumer == delivery.consumer
        ]
        assert len(kept) == 1, f"expected one failure for the delivery, got {len(kept)}"
        return FailureAssertion(kept[0], self._scenario.unit_of_work)

    def no_failure_was_kept(self) -> None:
        assert self._failures == []

    def the_outcome_is(self, outcome: DeliveryOutcome) -> None:
        self.the_result_is(outcome)

    def the_handler_ran(self, *calls: object) -> None:
        """What the recorder was called with, in order: events inline, commands deferred."""
        assert self._scenario.recorder.calls == list(calls)

    def the_handler_ran_times(self, times: int) -> None:
        assert len(self._scenario.recorder.calls) == times

    def the_follow_up_is_caused_by(self, delivery: EventDelivery) -> None:
        follow_up = self.an_event_was_published(FollowUpRecorded)
        assert follow_up.causation_id == delivery.message.event_id
        assert follow_up.correlation_id == delivery.message.correlation_id

    def it_was_sent_to(self, *consumers: str, redelivery: bool = False) -> None:
        """What went out on the transport: one delivery per consumer, in any order."""
        transport = self._scenario.transport
        assert isinstance(transport, FakeTransport)
        assert sorted(delivery.consumer for delivery in transport.published) == sorted(consumers)
        assert all(delivery.redelivery is redelivery for delivery in transport.published)

    def the_outbox_holds(self, count: int) -> None:
        assert len(self._scenario.unit_of_work.eventing_outbox.events) == count

    def the_listed_failures_are(self, *failures: EventFailure) -> None:
        items = self.the_response_is(200).body["items"]
        assert [(item["id"], item["eventName"]) for item in items] == [
            (str(failure.id), failure.event_name) for failure in failures
        ]


class FailureAssertion:
    def __init__(self, failure: EventFailure, unit_of_work: FakeUnitOfWork) -> None:
        self._failure = failure
        self._unit_of_work = unit_of_work

    def has_status(self, status: FailureStatus) -> Self:
        assert self._failure.status is status, f"the failure is {self._failure.status}"
        return self

    def counts_as_processed(self) -> Self:
        """A late delivery of its event to its consumer is a duplicate."""
        processed = (self._failure.event_id, self._failure.consumer)
        assert processed in self._unit_of_work.eventing_processed.committed
        return self
