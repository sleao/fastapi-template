"""Eventing commands: what staff do with a dead letter."""

from __future__ import annotations

from dataclasses import dataclass
from uuid import UUID


@dataclass(frozen=True, slots=True, kw_only=True)
class RedeliverFailure:
    failure_id: UUID


@dataclass(frozen=True, slots=True, kw_only=True)
class DiscardFailure:
    failure_id: UUID
    reason: str
