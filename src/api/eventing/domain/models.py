"""An event committed with its change, its way to a consumer, and a consumer's failure to
handle it, which staff may redeliver or discard."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import StrEnum
from typing import Any
from uuid import UUID

from api.eventing.domain.errors import DiscardReasonRequiredError, NotADeadLetterError
from api.shared.domain.identifiers import new_uuid
from api.shared.domain.time import utcnow


@dataclass(frozen=True, slots=True, kw_only=True)
class OutboxMessage:
    """An event as the outbox stores it and a transport carries it: the envelope, and the
    payload as JSON-safe values."""

    event_id: UUID
    name: str
    schema_version: int
    source: str
    payload: dict[str, Any]
    correlation_id: UUID | None
    causation_id: UUID | None
    occurred_at: datetime

    def to_json(self) -> dict[str, Any]:
        return {
            "event_id": str(self.event_id),
            "name": self.name,
            "schema_version": self.schema_version,
            "source": self.source,
            "payload": self.payload,
            "correlation_id": _optional_text(self.correlation_id),
            "causation_id": _optional_text(self.causation_id),
            "occurred_at": self.occurred_at.isoformat(),
        }

    @classmethod
    def from_json(cls, data: dict[str, Any]) -> OutboxMessage:
        return cls(
            event_id=UUID(data["event_id"]),
            name=data["name"],
            schema_version=int(data["schema_version"]),
            source=data["source"],
            payload=dict(data["payload"]),
            correlation_id=_optional_uuid(data.get("correlation_id")),
            causation_id=_optional_uuid(data.get("causation_id")),
            occurred_at=datetime.fromisoformat(data["occurred_at"]),
        )


@dataclass(frozen=True, slots=True)
class EventDelivery:
    """One message on its way to one consumer's handler."""

    consumer: str
    message: OutboxMessage
    #: Staff sent a dead letter again: a failure now is dead at once.
    redelivery: bool = False


@dataclass(frozen=True, slots=True, kw_only=True)
class Attempt:
    """Which try at a delivery this is, as the transport counts it."""

    number: int
    max_attempts: int
    redelivery: bool = False

    @property
    def is_last(self) -> bool:
        return self.redelivery or self.number >= self.max_attempts


class DeliveryOutcome(StrEnum):
    HANDLED = "handled"
    #: The consumer had handled the event already: delivery is at least once.
    DUPLICATE = "duplicate"
    #: It failed for the last time, or can never be handled as delivered.
    DEAD = "dead"


@dataclass(frozen=True, slots=True, kw_only=True)
class FailureCause:
    error_type: str
    description: str
    #: A retry would fail the same way.
    permanent: bool = False


class FailureStatus(StrEnum):
    #: The handler failed, and the transport retries it.
    RETRYING = "retrying"
    #: Never retried again: out of attempts, or it can never be handled as delivered.
    DEAD = "dead"
    #: A later delivery handled it.
    RECOVERED = "recovered"
    #: Staff sent the dead letter again, and it has not been handled yet.
    REDELIVERING = "redelivering"
    #: Staff decided it needs no handling, and said why.
    DISCARDED = "discarded"

    @property
    def awaits_staff(self) -> bool:
        return self in (FailureStatus.DEAD, FailureStatus.REDELIVERING)


@dataclass(kw_only=True)
class EventFailure:
    """One consumer's failure to handle one event, kept until it recovers or staff settle it."""

    event_id: UUID
    consumer: str
    event_name: str
    #: The ``OutboxMessage`` as JSON, so staff can send it again.
    message: dict[str, Any]
    status: FailureStatus = FailureStatus.RETRYING
    attempts: int = 0
    error_type: str = ""
    last_error: str = ""
    discard_reason: str | None = None
    id: UUID = field(default_factory=new_uuid)
    created_at: datetime = field(default_factory=utcnow)
    updated_at: datetime = field(default_factory=utcnow)

    @classmethod
    def of(cls, delivery: EventDelivery) -> EventFailure:
        return cls(
            event_id=delivery.message.event_id,
            consumer=delivery.consumer,
            event_name=delivery.message.name,
            message=delivery.message.to_json(),
        )

    @property
    def delivery(self) -> EventDelivery:
        return EventDelivery(self.consumer, OutboxMessage.from_json(self.message), redelivery=True)

    def record(self, cause: FailureCause, attempt: Attempt) -> None:
        """One more failed try; dead when it was the last or no retry could fix it."""
        dead = cause.permanent or attempt.is_last
        self.status = FailureStatus.DEAD if dead else FailureStatus.RETRYING
        self.attempts = max(self.attempts + 1, attempt.number)
        self.error_type = cause.error_type
        self.last_error = cause.description
        self.updated_at = utcnow()

    def recover(self) -> None:
        self.status = FailureStatus.RECOVERED
        self.updated_at = utcnow()

    def start_redelivery(self) -> None:
        self._expect_awaiting_staff()
        self.status = FailureStatus.REDELIVERING
        self.updated_at = utcnow()

    def discard(self, reason: str) -> None:
        self._expect_awaiting_staff()
        if not reason.strip():
            raise DiscardReasonRequiredError()
        self.status = FailureStatus.DISCARDED
        self.discard_reason = reason.strip()
        self.updated_at = utcnow()

    def _expect_awaiting_staff(self) -> None:
        if not self.status.awaits_staff:
            raise NotADeadLetterError(self.id, self.status)


def _optional_text(value: UUID | None) -> str | None:
    return None if value is None else str(value)


def _optional_uuid(value: str | None) -> UUID | None:
    return None if value is None else UUID(value)
