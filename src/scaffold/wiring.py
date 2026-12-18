"""Edits to existing files that connect a new module to the app.

Two kinds:

- ``MarkerInsertion``: the snippet goes on the lines just above a
  ``[new-module:<slot>]`` comment, at the comment's indentation. The markers
  sit where each list of modules ends (the UoW, the import-linter contracts,
  the app shell's navigation, …).
- ``TopImport``: import lines added after ``from __future__ import
  annotations``; ruff sorts them into place afterwards.

Every edit is planned in memory and checked before any file is written, so a
missing marker leaves the repository untouched.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from scaffold.render import substitute

FUTURE_IMPORT = "from __future__ import annotations\n"


class MissingMarkerError(LookupError):
    """A file lost the marker (or its ``from __future__`` line) an edit needs."""


@dataclass(frozen=True, slots=True)
class MarkerInsertion:
    path: str
    slot: str
    snippet: str


@dataclass(frozen=True, slots=True)
class TopImport:
    path: str
    snippet: str


Edit = MarkerInsertion | TopImport


def marker_comment(slot: str) -> str:
    return f"[new-module:{slot}]"


def insert_at_marker(text: str, slot: str, snippet: str, *, path: str) -> str:
    marker = marker_comment(slot)
    lines = text.splitlines(keepends=True)
    matches = [index for index, line in enumerate(lines) if marker in line]
    if len(matches) != 1:
        raise MissingMarkerError(f"{path}: expected one {marker} comment, found {len(matches)}")
    (marker_index,) = matches
    marker_line = lines[marker_index]
    indentation = marker_line[: len(marker_line) - len(marker_line.lstrip())]
    inserted = [
        (indentation + snippet_line if snippet_line.strip() else "") + "\n"
        for snippet_line in snippet.removesuffix("\n").split("\n")
    ]
    return "".join(lines[:marker_index] + inserted + lines[marker_index:])


def insert_top_import(text: str, snippet: str, *, path: str) -> str:
    if FUTURE_IMPORT not in text:
        raise MissingMarkerError(f"{path}: no '{FUTURE_IMPORT.strip()}' line to import after")
    head, tail = text.split(FUTURE_IMPORT, 1)
    return head + FUTURE_IMPORT + "\n" + snippet.rstrip("\n") + "\n" + tail


def plan_edits(root: Path, edits: list[Edit], tokens: dict[str, str]) -> dict[Path, str]:
    """The new content of every file the edits touch, without writing anything."""
    contents: dict[Path, str] = {}
    for edit in edits:
        file_path = root / edit.path
        if file_path not in contents:
            contents[file_path] = file_path.read_text()
        snippet = substitute(edit.snippet, tokens)
        if isinstance(edit, MarkerInsertion):
            contents[file_path] = insert_at_marker(
                contents[file_path], edit.slot, snippet, path=edit.path
            )
        else:
            contents[file_path] = insert_top_import(contents[file_path], snippet, path=edit.path)
    return contents
