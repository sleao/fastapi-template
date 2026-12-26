"""Turns a fresh copy of the template into a project.

``python -m scaffold.project --name ... --slug ... --description ... [--no-web] [--no-eventing]``

Copier runs it (``copier.yml``) right after it copies the template, on every
``copier copy`` and on the fresh copies ``copier update`` makes to compute its
diff, so a project and its updates go through the same steps:

1. **Identity**: the template's name, description, package names and database
   name become the project's. Each is an exact text, found once, so a template
   edit that moves one fails ``tests/scaffold/test_project.py``.
2. **Blocks**: lines between ``[template-only]`` markers go (they describe the
   template itself); lines between ``[web-only]`` markers stay or go with
   ``web/``, and lines between ``[eventing-only]`` markers with eventing. A
   marker is a line of its own, as a ``#``, ``//`` or ``<!-- -->`` comment. The
   marker lines always go.
3. **No web/** (``--no-web``): web/ and everything only it uses are deleted.
4. **No eventing** (``--no-eventing``): the eventing module, the task queue,
   the worker and their tests and docs are deleted, and procrastinate leaves
   ``uv.lock`` with every package only it needed.
5. **This file** and its test are deleted: a project never runs it again
   (``copier update`` runs the new template's copy).

Everything is planned and checked before a file is written. The template repo
itself never runs this: it stays a working project with its markers.
Standard library only, and no syntax newer than Python 3.10: it runs on the
Python that runs Copier, before any dependency is installed.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import sys
from dataclasses import dataclass
from pathlib import Path

TEMPLATE_NAME = "FastAPI Domain Template"
TEMPLATE_SLUG = "fastapi-domain-template"
TEMPLATE_DESCRIPTION = "A modular-monolith FastAPI app in the cosmic-python layout."
TEMPLATE_DATABASE = "app"

SLUG = re.compile(r"^[a-z][a-z0-9]*(-[a-z0-9]+)*$")
MARKER = re.compile(
    r"^\s*(?:#|//|<!--)\s*\[(/?)(template-only|web-only|eventing-only)\]\s*(?:-->)?\s*$"
)

# Paths only web/ uses, deleted with it.
WEB_PATHS = (
    "web",
    "docs/frontend.md",
    ".claude/rules/web-components.md",
    ".claude/rules/web-features.md",
    "src/scaffold/templates/web",
)
# Paths only eventing uses, deleted with it. What is left of it in shared files
# sits between [eventing-only] markers.
EVENTING_PATHS = (
    "src/api/eventing",
    "src/api/entrypoints/eventing.py",
    "src/api/entrypoints/runtime.py",
    "src/api/entrypoints/worker.py",
    "src/api/shared/infrastructure/subscriptions.py",
    "src/api/shared/infrastructure/tasks.py",
    "tests/eventing",
    "tests/integration/test_event_delivery.py",
    "tests/architecture/test_event_handlers.py",
    "docs/eventing.md",
    "src/scaffold/templates/eventing",
)
# The dependency only eventing has; uv.lock loses it and what only it pulls in.
EVENTING_DEPENDENCY = "procrastinate"
# The template's own machinery, deleted from every project.
TEMPLATE_PATHS = ("src/scaffold/project.py", "tests/scaffold/test_project.py")
# Never scanned for markers: dependencies, caches, generated output.
SKIPPED_DIRECTORIES = frozenset(
    {".git", ".venv", "node_modules", "__pycache__", ".pytest_cache", ".ruff_cache", "dist"}
)


class InitProjectError(ValueError):
    """The template is not in the shape init-project expects; nothing was written."""


@dataclass(frozen=True, slots=True)
class Project:
    name: str
    slug: str
    description: str
    with_web: bool = True
    with_eventing: bool = True

    def __post_init__(self) -> None:
        if not SLUG.match(self.slug):
            raise InitProjectError(f"slug {self.slug!r} must be kebab-case, like my-app")
        if not self.name.strip() or "\n" in self.name or "\n" in self.description:
            raise InitProjectError("name and description are one non-empty line each")

    @property
    def database(self) -> str:
        return self.slug.replace("-", "_")


@dataclass(frozen=True, slots=True)
class Replacement:
    path: str
    old: str
    new: str


def _string(value: str) -> str:
    """A double-quoted literal, valid in Python, TOML, JSON and TypeScript."""
    return json.dumps(value, ensure_ascii=False)


def identity_replacements(project: Project) -> list[Replacement]:
    name, description = _string(project.name), _string(project.description)
    replacements = [
        Replacement(
            "pyproject.toml", f'name = "{TEMPLATE_SLUG}"', f"name = {_string(project.slug)}"
        ),
        Replacement(
            "pyproject.toml",
            f'description = "{TEMPLATE_DESCRIPTION}"',
            f"description = {description}",
        ),
        Replacement(
            "uv.lock",
            f'name = "{TEMPLATE_SLUG}"\nversion = "0.1.0"\nsource = {{ virtual = "." }}',
            f'name = "{project.slug}"\nversion = "0.1.0"\nsource = {{ virtual = "." }}',
        ),
        Replacement("src/api/entrypoints/main.py", f'title="{TEMPLATE_NAME}"', f"title={name}"),
        Replacement(
            "src/api/entrypoints/main.py",
            f'description="{TEMPLATE_DESCRIPTION}"',
            f"description={description}",
        ),
        Replacement(
            "README.md", f"# {TEMPLATE_NAME}\n", f"# {project.name}\n\n{project.description}\n"
        ),
        Replacement(
            "src/api/shared/infrastructure/session.py",
            f'database: str = "{TEMPLATE_DATABASE}"',
            f'database: str = "{project.database}"',
        ),
        Replacement(
            "docker-compose.yml",
            f"${{PG_DATABASE:-{TEMPLATE_DATABASE}}}",
            f"${{PG_DATABASE:-{project.database}}}",
        ),
        Replacement(
            ".env.tpl", f"PG_DATABASE={TEMPLATE_DATABASE}\n", f"PG_DATABASE={project.database}\n"
        ),
    ]
    if project.with_web:
        replacements += [
            Replacement(
                "web/package.json", f'"name": "{TEMPLATE_SLUG}"', f'"name": "{project.slug}"'
            ),
            Replacement(
                "web/index.html",
                f"<title>{TEMPLATE_NAME}</title>",
                f"<title>{_html(project.name)}</title>",
            ),
            Replacement(
                "web/src/shared/config/app.ts",
                f'APP_NAME = "{TEMPLATE_NAME}"',
                f"APP_NAME = {name}",
            ),
            Replacement(
                "web/src/shared/config/app.ts",
                f'APP_DESCRIPTION = "{TEMPLATE_DESCRIPTION}"',
                f"APP_DESCRIPTION = {description}",
            ),
        ]
    return replacements


def _html(text: str) -> str:
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


# Single lines that read differently without web/ (a block can't split a line).
NO_WEB_REPLACEMENTS = [
    Replacement(
        "justfile",
        "[doc('Every gate, back and front: what CI runs.')]\n"
        "check: lint lint-imports test lint-web api-types-check test-web\n",
        "[doc('Every gate: what CI runs.')]\ncheck: lint lint-imports test\n",
    ),
    Replacement(
        "justfile",
        "    if [ -f web/package.json ]; then just api-types && cd web && pnpm routes"
        " && pnpm lint:fix; fi\n",
        "",
    ),
]


LOCK_SEPARATOR = "\n[[package]]\n"
LOCK_NAME = re.compile(r'^name = "([^"]+)"$', re.MULTILINE)
LOCK_REFERENCE = re.compile(r'^\s*\{ name = "([^"]+)"', re.MULTILINE)


def prune_lock(text: str, *, root: str, dependency: str) -> str:
    """``uv.lock`` without ``root``'s ``dependency``, nor what only it needed.

    What ``uv lock`` writes once the dependency leaves ``pyproject.toml``, done
    on the text: Copier's Python has no TOML parser before 3.11, and ``uv lock``
    may need the network.
    """
    header, *blocks = text.split(LOCK_SEPARATOR)
    by_name: dict[str, str] = {}
    for block in blocks:
        name = LOCK_NAME.match(block)
        if name is None:
            raise InitProjectError(f"uv.lock: a [[package]] starts without a name: {block[:40]!r}")
        by_name[name.group(1)] = block
    if root not in by_name:
        raise InitProjectError(f"uv.lock: no package {root!r}")
    reference = re.compile(rf'^\s*\{{ name = "{re.escape(dependency)}"[ ,].*\n', re.MULTILINE)
    by_name[root], removed = reference.subn("", by_name[root])
    if removed != 2:  # once as a dependency, once in the metadata's requires-dist
        raise InitProjectError(
            f"uv.lock: expected {dependency!r} twice in {root!r}, found it {removed} times"
        )

    reachable: set[str] = set()
    pending = [root]
    while pending:
        name = pending.pop()
        if name not in reachable:
            reachable.add(name)
            pending += LOCK_REFERENCE.findall(by_name[name])
    kept = [block for name, block in by_name.items() if name in reachable]
    return LOCK_SEPARATOR.join([header, *kept])


def strip_blocks(text: str, *, keep: frozenset[str], path: str) -> str:
    """Drops the marker lines, and the lines of every block not in ``keep``."""
    kept_lines: list[str] = []
    open_blocks: list[str] = []
    for line_number, line in enumerate(text.splitlines(keepends=True), start=1):
        marker = MARKER.match(line)
        if marker is None:
            if all(block in keep for block in open_blocks):
                kept_lines.append(line)
            continue
        closing, block = marker.groups()
        if not closing:
            open_blocks.append(block)
        elif not open_blocks or open_blocks.pop() != block:
            raise InitProjectError(f"{path}:{line_number}: [/{block}] closes no [{block}]")
    if open_blocks:
        raise InitProjectError(f"{path}: [{open_blocks[-1]}] is never closed")
    return "".join(kept_lines)


def _text_files(root: Path) -> list[Path]:
    found: list[Path] = []
    for directory, subdirectories, file_names in os.walk(root):
        subdirectories[:] = sorted(set(subdirectories) - SKIPPED_DIRECTORIES)
        found += [Path(directory) / file_name for file_name in sorted(file_names)]
    return found


def _read_text(path: Path) -> str | None:
    try:
        return path.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        return None


def has_markers(text: str) -> bool:
    return any(MARKER.match(line) for line in text.splitlines())


def plan(root: Path, project: Project) -> tuple[dict[Path, str], list[Path]]:
    """The new content of every file that changes, and the paths to delete."""
    deleted = [root / path for path in TEMPLATE_PATHS]
    if not project.with_web:
        deleted += [root / path for path in WEB_PATHS]
    if not project.with_eventing:
        deleted += [root / path for path in EVENTING_PATHS]
    kept_blocks = {"web-only": project.with_web, "eventing-only": project.with_eventing}
    keep = frozenset(block for block, kept in kept_blocks.items() if kept)

    contents: dict[Path, str] = {}
    for path in _text_files(root):
        if any(path == gone or gone in path.parents for gone in deleted):
            continue
        text = _read_text(path)
        if text is not None and has_markers(text):
            contents[path] = strip_blocks(text, keep=keep, path=str(path.relative_to(root)))

    if not project.with_eventing:
        lock = root / "uv.lock"
        contents[lock] = prune_lock(
            contents.get(lock) or lock.read_text(encoding="utf-8"),
            root=TEMPLATE_SLUG,
            dependency=EVENTING_DEPENDENCY,
        )

    replacements = identity_replacements(project)
    if not project.with_web:
        replacements += NO_WEB_REPLACEMENTS
    for replacement in replacements:
        path = root / replacement.path
        if path not in contents:
            if not path.exists():
                raise InitProjectError(f"{replacement.path} is missing")
            contents[path] = path.read_text(encoding="utf-8")
        found = contents[path].count(replacement.old)
        if found != 1:
            raise InitProjectError(
                f"{replacement.path}: expected {replacement.old!r} once, found it {found} times"
            )
        contents[path] = contents[path].replace(replacement.old, replacement.new)
    return contents, deleted


def init_project(root: Path, project: Project) -> list[Path]:
    """Applies the plan; returns the paths it changed or deleted."""
    contents, deleted = plan(root, project)
    for path in deleted:
        if path.is_dir():
            shutil.rmtree(path)
        elif path.exists():
            path.unlink()
    for path, text in contents.items():
        path.write_text(text, encoding="utf-8")
    return sorted(contents) + deleted


def main(arguments: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m scaffold.project")
    parser.add_argument("--name", required=True, help="as people read it: My App")
    parser.add_argument("--slug", required=True, help="kebab-case: my-app")
    parser.add_argument("--description", required=True, help="one line")
    parser.add_argument("--web", action=argparse.BooleanOptionalAction, default=True)
    parser.add_argument("--eventing", action=argparse.BooleanOptionalAction, default=True)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[2])
    parsed = parser.parse_args(arguments)
    try:
        project = Project(
            parsed.name,
            parsed.slug,
            parsed.description,
            with_web=parsed.web,
            with_eventing=parsed.eventing,
        )
        changed = init_project(parsed.root, project)
    except InitProjectError as error:
        print(f"init-project: {error}", file=sys.stderr)
        return 1
    print(f"init-project: {project.name}, {len(changed)} paths changed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
