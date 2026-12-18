"""The request or event delivery an event is recorded in.

Every event takes its ``correlation_id`` and ``causation_id`` from here, so an
event recorded while handling another one links back to it and to the request
that started the chain. The HTTP middleware and the event delivery set them.
"""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from contextvars import ContextVar
from uuid import UUID

_correlation_id: ContextVar[UUID | None] = ContextVar("correlation_id", default=None)
_causation_id: ContextVar[UUID | None] = ContextVar("causation_id", default=None)


def current_correlation_id() -> UUID | None:
    return _correlation_id.get()


def current_causation_id() -> UUID | None:
    return _causation_id.get()


@contextmanager
def recording_context(
    *, correlation_id: UUID | None, causation_id: UUID | None = None
) -> Iterator[None]:
    """Events recorded inside the block carry these ids."""
    correlation_token = _correlation_id.set(correlation_id)
    causation_token = _causation_id.set(causation_id)
    try:
        yield
    finally:
        _causation_id.reset(causation_token)
        _correlation_id.reset(correlation_token)
