"""The event envelope: required class attributes, source, and the recording context."""

from __future__ import annotations

from dataclasses import dataclass
from typing import ClassVar
from uuid import uuid4

import pytest

from api.shared.domain.events import Event, is_public
from api.shared.domain.request_context import recording_context
from tests.eventing.events import BILLING_PUBLIC_EVENTS, InvoiceDrafted, InvoiceSettled
from tests.factory import create_thing_happened


class TestEventClass:
    def test_an_event_without_a_name_does_not_define(self) -> None:
        """GIVEN an event class with no `name` WHEN it is defined THEN TypeError."""
        with pytest.raises(TypeError, match="name"):

            @dataclass(frozen=True, slots=True, kw_only=True)
            class Nameless(Event):
                schema_version: ClassVar[int] = 1
                source: ClassVar[str] = "tests"

    def test_source_is_the_declaring_module(self) -> None:
        """GIVEN an event declared in billing's domain/events WHEN it sets no source
        THEN its source is billing."""

        class InvoiceVoided(Event):
            __module__ = BILLING_PUBLIC_EVENTS
            name: ClassVar[str] = "billing.invoice_voided"
            schema_version: ClassVar[int] = 1

        assert InvoiceVoided.source == "billing"

    def test_public_is_where_it_is_declared(self) -> None:
        assert is_public(InvoiceSettled)
        assert not is_public(InvoiceDrafted)


class TestRecordingContext:
    def test_an_event_takes_the_ids_of_its_context(self) -> None:
        """GIVEN a recording context WHEN an event is made in it THEN it carries both ids."""
        correlation_id, causation_id = uuid4(), uuid4()

        with recording_context(correlation_id=correlation_id, causation_id=causation_id):
            event = create_thing_happened()

        assert event.correlation_id == correlation_id
        assert event.causation_id == causation_id

    def test_outside_a_context_the_ids_are_empty(self) -> None:
        event = create_thing_happened()

        assert event.correlation_id is None
        assert event.causation_id is None
