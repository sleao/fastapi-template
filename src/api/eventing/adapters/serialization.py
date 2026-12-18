"""An event to an outbox message and back.

The payload is the event's own fields as JSON-safe values. Decoding reads them
back through the event class's type hints: a field it doesn't declare is
ignored, so adding an optional field is backwards compatible.
"""

from __future__ import annotations

import dataclasses
import types
import typing
from datetime import date, datetime
from decimal import Decimal
from enum import Enum
from typing import Any
from uuid import UUID

from api.eventing.domain.models import OutboxMessage
from api.shared.domain.events import ENVELOPE_FIELDS, Event


class UndecodableEventError(ValueError):
    """The payload doesn't fit the event class: a retry would fail the same way."""


def to_message(event: Event) -> OutboxMessage:
    payload = {
        event_field.name: _encode(getattr(event, event_field.name))
        for event_field in dataclasses.fields(event)
        if event_field.name not in ENVELOPE_FIELDS
    }
    return OutboxMessage(
        event_id=event.event_id,
        name=event.name,
        schema_version=event.schema_version,
        source=event.source,
        payload=payload,
        correlation_id=event.correlation_id,
        causation_id=event.causation_id,
        occurred_at=event.occurred_at,
    )


def to_event[E: Event](event_type: type[E], message: OutboxMessage) -> E:
    hints = typing.get_type_hints(event_type)
    declared = {event_field.name for event_field in dataclasses.fields(event_type)}
    try:
        payload = {
            field_name: _decode(value, hints[field_name])
            for field_name, value in message.payload.items()
            if field_name in declared and field_name not in ENVELOPE_FIELDS
        }
        return event_type(
            event_id=message.event_id,
            occurred_at=message.occurred_at,
            correlation_id=message.correlation_id,
            causation_id=message.causation_id,
            **payload,
        )
    except (TypeError, ValueError, KeyError) as error:
        raise UndecodableEventError(f"{message.name}: {error}") from error


def _encode(value: Any) -> Any:
    if isinstance(value, Enum):
        return _encode(value.value)
    if isinstance(value, UUID | Decimal):
        return str(value)
    if isinstance(value, datetime | date):
        return value.isoformat()
    if isinstance(value, list | tuple | frozenset | set):
        return [_encode(item) for item in value]
    if isinstance(value, dict):
        return {str(key): _encode(item) for key, item in value.items()}
    return value


def _decode(value: Any, hint: Any) -> Any:
    hint = _unwrap_new_type(hint)
    origin = typing.get_origin(hint)
    if value is None:
        return None
    if origin in (typing.Union, types.UnionType):
        return _decode_union(value, typing.get_args(hint))
    if origin in (list, tuple, frozenset, set):
        item_hints = typing.get_args(hint) or (Any,)
        return origin(_decode(item, item_hints[0]) for item in value)
    if isinstance(hint, type) and issubclass(hint, Enum | UUID | Decimal):
        return hint(value)
    if hint is datetime:
        return datetime.fromisoformat(value)
    if hint is date:
        return date.fromisoformat(value)
    return value


def _decode_union(value: Any, members: tuple[Any, ...]) -> Any:
    concrete = [member for member in members if member is not type(None)]
    return _decode(value, concrete[0]) if len(concrete) == 1 else value


def _unwrap_new_type(hint: Any) -> Any:
    while hasattr(hint, "__supertype__"):
        hint = hint.__supertype__
    return hint
