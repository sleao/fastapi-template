"""Eventing HTTP schemas — camelCase on the wire via ``BaseSchema``."""

from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import Field

from api.eventing.domain.models import EventFailure, FailureStatus
from api.shared.entrypoints.schemas import BaseSchema, PaginationMeta


class DiscardFailureRequest(BaseSchema):
    reason: str = Field(min_length=1, max_length=2000)


class EventFailureResponse(BaseSchema):
    id: UUID
    event_id: UUID
    consumer: str
    event_name: str
    status: FailureStatus
    attempts: int
    error_type: str
    last_error: str
    discard_reason: str | None
    created_at: datetime
    updated_at: datetime

    @classmethod
    def from_domain(cls, failure: EventFailure) -> "EventFailureResponse":
        return cls(
            id=failure.id,
            event_id=failure.event_id,
            consumer=failure.consumer,
            event_name=failure.event_name,
            status=failure.status,
            attempts=failure.attempts,
            error_type=failure.error_type,
            last_error=failure.last_error,
            discard_reason=failure.discard_reason,
            created_at=failure.created_at,
            updated_at=failure.updated_at,
        )


class EventFailureListResponse(BaseSchema):
    items: list[EventFailureResponse]
    meta: PaginationMeta

    @classmethod
    def from_page(
        cls, failures: list[EventFailure], *, page: int, per_page: int, total: int
    ) -> "EventFailureListResponse":
        return cls(
            items=[EventFailureResponse.from_domain(failure) for failure in failures],
            meta=PaginationMeta.build(page=page, per_page=per_page, total=total),
        )
