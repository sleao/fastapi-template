"""The business modules under ``src/api``, found on disk.

Architecture tests iterate over these instead of a hand-kept list, so a new
module (``just new-module``) is covered the moment it exists.
"""

from __future__ import annotations

from pathlib import Path

SOURCE_ROOT = Path(__file__).resolve().parents[2] / "src" / "api"

# Packages under api/ that are wiring, not business modules.
NOT_MODULES = {"shared", "entrypoints"}

MODULES = sorted(
    path.parent.name
    for path in SOURCE_ROOT.glob("*/__init__.py")
    if path.parent.name not in NOT_MODULES
)


def modules_with(relative_path: str) -> list[str]:
    """The modules that have ``relative_path`` (e.g. ``"settings.py"``)."""
    return [module for module in MODULES if (SOURCE_ROOT / module / relative_path).exists()]
