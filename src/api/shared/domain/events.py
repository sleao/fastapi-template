"""The event envelope every module's events extend.

A handler appends events to ``unit_of_work.collected_events``; the commit hands
them to the unit of work's publishers in the same transaction
(``api.entrypoints.unit_of_work``). With eventing, its publisher writes them to
the outbox and eventing delivers each to its subscribers after the commit.

Each module keeps its events in ``domain/events/``: ``public.py`` for the ones
another module handles (a versioned contract), ``_private.py`` for the ones
only the module itself may handle. An event starts private.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import ClassVar
from uuid import UUID

from api.shared.domain.identifiers import new_uuid
from api.shared.domain.request_context import current_causation_id, current_correlation_id
from api.shared.domain.time import utcnow

#: The envelope fields every event carries; the rest of its fields are its payload.
ENVELOPE_FIELDS = frozenset({"event_id", "occurred_at", "correlation_id", "causation_id"})


@dataclass(frozen=True, slots=True, kw_only=True)
class Event:
    """Immutable record that something happened, named as a fact.

    A subclass sets ``name`` (unique, and never renamed once something handles
    it) and ``schema_version``; ``source`` comes from its declaring module.
    """

    event_id: UUID = field(default_factory=new_uuid)
    occurred_at: datetime = field(default_factory=utcnow)
    correlation_id: UUID | None = field(default_factory=current_correlation_id)
    #: The event whose handling recorded this one.
    causation_id: UUID | None = field(default_factory=current_causation_id)

    name: ClassVar[str]
    schema_version: ClassVar[int]
    source: ClassVar[str]

    def __init_subclass__(cls, **kwargs: object) -> None:
        super().__init_subclass__(**kwargs)
        if "source" not in vars(cls):
            module = declaring_module(cls)
            if module is not None:
                cls.source = module
        for required in ("name", "schema_version", "source"):
            if getattr(cls, required, None) in (None, ""):
                raise TypeError(f"{cls.__qualname__} must define class attribute `{required}`")


def declaring_module(event_type: type[Event]) -> str | None:
    """``billing`` for ``api.billing.domain.events.public``; None outside a module's domain."""
    parts = event_type.__module__.split(".")
    if parts[0] != "api" or "domain" not in parts[2:]:
        return None
    return parts[parts.index("domain", 2) - 1]


def is_public(event_type: type[Event]) -> bool:
    """Declared in its module's ``domain/events/public.py``, so any module may handle it."""
    return event_type.__module__.endswith(".domain.events.public")
