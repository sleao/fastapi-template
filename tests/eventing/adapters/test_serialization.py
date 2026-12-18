"""An event to an outbox message and back, and the message as JSON."""

from __future__ import annotations

import json

import pytest

from api.eventing.adapters.serialization import UndecodableEventError, to_event, to_message
from api.eventing.domain.models import OutboxMessage
from tests.eventing.events import ThingHappened
from tests.factory import create_thing_happened


class TestRoundTrip:
    def test_an_event_survives_the_outbox_and_json(self) -> None:
        """GIVEN an event with UUID, Decimal, datetime, enum, optional and tuple fields
        WHEN it goes to a message, through JSON and back THEN it is equal."""
        event = create_thing_happened()

        message = to_message(event)
        through_json = OutboxMessage.from_json(json.loads(json.dumps(message.to_json())))

        assert to_event(ThingHappened, through_json) == event

    def test_the_payload_leaves_the_envelope_out(self) -> None:
        message = to_message(create_thing_happened())

        assert "event_id" not in message.payload
        assert message.payload["amount"] == "12.50"


class TestCompatibility:
    def test_a_field_the_class_does_not_declare_is_ignored(self) -> None:
        """GIVEN a producer that added a field WHEN an older consumer decodes THEN it ignores it."""
        event = create_thing_happened()
        message = to_message(event)
        extended = OutboxMessage.from_json(
            {**message.to_json(), "payload": {**message.payload, "added_later": 1}}
        )

        assert to_event(ThingHappened, extended) == event

    def test_a_missing_required_field_is_undecodable(self) -> None:
        message = to_message(create_thing_happened())
        payload = {key: value for key, value in message.payload.items() if key != "thing_id"}
        truncated = OutboxMessage.from_json({**message.to_json(), "payload": payload})

        with pytest.raises(UndecodableEventError):
            to_event(ThingHappened, truncated)
