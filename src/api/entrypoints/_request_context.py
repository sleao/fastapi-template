"""Each request's correlation id, which every event it records carries.

Taken from the ``X-Correlation-ID`` header when it is a UUID, else new, and
echoed on the response so a client can quote it.
"""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from uuid import UUID

from fastapi import FastAPI, Request, Response

from api.shared.domain.identifiers import new_uuid
from api.shared.domain.request_context import recording_context

CORRELATION_HEADER = "X-Correlation-ID"


def register_request_context(app: FastAPI) -> None:
    @app.middleware("http")
    async def record_correlation(
        request: Request, call_next: Callable[[Request], Awaitable[Response]]
    ) -> Response:
        correlation_id = _parse(request.headers.get(CORRELATION_HEADER)) or new_uuid()
        with recording_context(correlation_id=correlation_id):
            response = await call_next(request)
        response.headers[CORRELATION_HEADER] = str(correlation_id)
        return response


def _parse(value: str | None) -> UUID | None:
    try:
        return UUID(value) if value else None
    except ValueError:
        return None
