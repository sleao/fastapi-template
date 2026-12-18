"""Renders a template tree: ``[[token]]`` in file paths and contents.

A template is any file under ``templates/<tree>/`` ending in ``.tmpl``; it is
written at the same relative path, tokens substituted and ``.tmpl`` dropped.
The suffix keeps ruff, pytest, tsc and the router plugin away from templates.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

TEMPLATES_ROOT = Path(__file__).parent / "templates"
TOKEN = re.compile(r"\[\[(\w+)\]\]")
TEMPLATE_SUFFIX = ".tmpl"


class UnknownTokenError(KeyError):
    """A template names a token ``ModuleNames.tokens()`` does not define."""


@dataclass(frozen=True, slots=True)
class RenderedFile:
    path: Path  # relative to the repository root
    content: str


def substitute(text: str, tokens: dict[str, str]) -> str:
    def replace(match: re.Match[str]) -> str:
        token = match.group(1)
        if token not in tokens:
            raise UnknownTokenError(f"unknown template token [[{token}]]")
        return tokens[token]

    return TOKEN.sub(replace, text)


def render_tree(tree: str, tokens: dict[str, str]) -> list[RenderedFile]:
    """Every template under ``templates/<tree>/``, rendered."""
    tree_root = TEMPLATES_ROOT / tree
    rendered: list[RenderedFile] = []
    for template_path in sorted(tree_root.rglob(f"*{TEMPLATE_SUFFIX}")):
        relative = template_path.relative_to(tree_root).as_posix()
        destination = substitute(relative.removesuffix(TEMPLATE_SUFFIX), tokens)
        content = substitute(template_path.read_text(), tokens)
        rendered.append(RenderedFile(path=Path(destination), content=content))
    return rendered
