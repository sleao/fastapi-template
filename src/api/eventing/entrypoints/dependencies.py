"""Eventing's FastAPI dependencies."""

from __future__ import annotations

from typing import Annotated

from fastapi import Depends

from api.eventing.adapters.procrastinate_transport import ProcrastinateTransport
from api.eventing.adapters.transport import EventTransport
from api.shared.infrastructure.tasks import task_app


def get_event_transport() -> EventTransport:  # pragma: no cover
    return ProcrastinateTransport(task_app)


EventTransportDep = Annotated[EventTransport, Depends(get_event_transport)]
