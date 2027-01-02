"""The relay: outbox to transport, once per consumer, rows deleted once published."""

from __future__ import annotations

import pytest

from tests.events import FollowUpRecorded, ThingHappened
from tests.factory import create_thing_happened


class TestRelay:
    async def test_each_event_goes_to_each_of_its_consumers_once(self, given, when, then):
        given.consumers_of(ThingHappened, "billing", "audit")
        handled = create_thing_happened()
        given.committed_events(handled, FollowUpRecorded(thing_id=handled.thing_id))

        await when.the_relay_runs(batch_size=1)

        then.the_result_is(2)
        then.it_was_sent_to("audit", "billing")
        then.the_outbox_holds(0)

    async def test_a_failed_publish_keeps_the_outbox(self, given, when, then):
        given.consumers_of(ThingHappened, "billing")
        given.committed_events(create_thing_happened())
        given.the_transport_is_down()

        with pytest.raises(ConnectionError):
            await when.the_relay_runs()

        then.the_outbox_holds(1)
