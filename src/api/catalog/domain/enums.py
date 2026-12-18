"""Catalog enums — stored as their values (``string_enum``), read back as the enum."""

from __future__ import annotations

from enum import StrEnum


class ProductStatus(StrEnum):
    ACTIVE = "ACTIVE"
    DISCONTINUED = "DISCONTINUED"
