"""Eventing HTTP routes — ``/eventing/failures/*``: where a dead letter is looked at,
sent again or discarded.

Staff-only in a real deployment: put an authorization check on these routes
when the auth seam knows roles.
"""

from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, Query

from api.eventing.domain.commands import DiscardFailure, RedeliverFailure
from api.eventing.domain.models import FailureStatus
from api.eventing.entrypoints.dependencies import EventTransportDep
from api.eventing.entrypoints.schemas import (
    DiscardFailureRequest,
    EventFailureListResponse,
    EventFailureResponse,
)
from api.eventing.service_layer import commands, queries
from api.shared.entrypoints.schemas import PaginationParams
from api.shared.infrastructure.auth import CurrentUserDep
from api.shared.infrastructure.dependencies import UnitOfWorkDep

router = APIRouter(prefix="/eventing/failures", tags=["eventing"])


@router.get("", response_model=EventFailureListResponse)
async def list_failures(
    unit_of_work: UnitOfWorkDep,
    _user: CurrentUserDep,
    pagination: PaginationParams = Depends(),
    status: FailureStatus | None = Query(None),
) -> EventFailureListResponse:
    failures, total = await queries.list_failures(
        unit_of_work, status=status, limit=pagination.limit, offset=pagination.offset
    )
    return EventFailureListResponse.from_page(
        failures, page=pagination.page, per_page=pagination.per_page, total=total
    )


@router.post("/{failure_id}/redeliver", response_model=EventFailureResponse)
async def redeliver_failure(
    failure_id: UUID,
    unit_of_work: UnitOfWorkDep,
    transport: EventTransportDep,
    _user: CurrentUserDep,
) -> EventFailureResponse:
    failure = await commands.redeliver_failure(
        RedeliverFailure(failure_id=failure_id), unit_of_work, transport
    )
    return EventFailureResponse.from_domain(failure)


@router.post("/{failure_id}/discard", response_model=EventFailureResponse)
async def discard_failure(
    failure_id: UUID,
    body: DiscardFailureRequest,
    unit_of_work: UnitOfWorkDep,
    _user: CurrentUserDep,
) -> EventFailureResponse:
    failure = await commands.discard_failure(
        DiscardFailure(failure_id=failure_id, reason=body.reason), unit_of_work
    )
    return EventFailureResponse.from_domain(failure)
