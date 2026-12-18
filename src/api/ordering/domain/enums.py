"""Ordering enums — stored as their values (``string_enum``), read back as the enum."""

from __future__ import annotations

from enum import StrEnum


class OrderStatus(StrEnum):
    PLACED = "PLACED"
    CANCELLED = "CANCELLED"
