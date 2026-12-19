"""Pure-Python identifier helpers and semantic UUID aliases.

A single shared id factory (``new_uuid``) so every module's domain models agree
on one implementation, plus semantic aliases over ``UUID`` so a command field
reads as ``InvoiceId`` rather than an anonymous ``UUID`` and a mix-up is
easier to spot in review.

The aliases are plain ``type`` statements — documentation only, no runtime
enforcement. ``just new-module`` adds one per aggregate.

This module is part of the domain layer: pure Python only.
"""

from __future__ import annotations

import uuid
from uuid import UUID


def new_uuid() -> UUID:
    """Return a fresh time-ordered UUID7 (sortable by creation time)."""
    return uuid.uuid7()


# Semantic id aliases — readability only (see module docstring).
# [new-module:ids]
