"""Eventing errors."""

from __future__ import annotations

from uuid import UUID

from api.shared.domain.errors import ConflictError, NotFoundError, ValidationError


class EventFailureNotFoundError(NotFoundError):
    def __init__(self, failure_id: UUID) -> None:
        super().__init__(f"Event failure {failure_id} not found")


class NotADeadLetterError(ConflictError):
    """Only a dead letter, or one redelivered with no answer yet, awaits staff."""

    def __init__(self, failure_id: UUID, status: str) -> None:
        super().__init__(f"Event failure {failure_id} is {status}, not awaiting staff")


class DiscardReasonRequiredError(ValidationError):
    payload = {"code": "discard_reason_required"}

    def __init__(self) -> None:
        super().__init__("Discarding a dead letter needs a reason")
