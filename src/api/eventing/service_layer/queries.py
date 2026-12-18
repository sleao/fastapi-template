"""Eventing reads: the failures staff look at."""

from __future__ import annotations

from api.eventing.domain.models import EventFailure, FailureStatus
from api.shared.infrastructure.unit_of_work import AbstractUnitOfWork


async def list_failures(
    unit_of_work: AbstractUnitOfWork, *, status: FailureStatus | None, limit: int, offset: int
) -> tuple[list[EventFailure], int]:
    async with unit_of_work:
        return await unit_of_work.eventing_failures.list_page(
            status=status, limit=limit, offset=offset
        )
