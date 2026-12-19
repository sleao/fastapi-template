"""``python -m scaffold new-module <module> <entity> [--plural <entities>]``
and ``python -m scaffold init-project --name ... --slug ... [--no-web]``.

``new-module`` writes a working module (one aggregate with a name and a description, CRUD
over HTTP, tests at every layer) under src/api/<module> and tests/<module>,
plus its frontend feature and pages when web/ exists, and connects both to the
app (edits.py). ``just new-module`` runs this, then formats, regenerates the
API types and the route tree. ``init-project`` turns a fresh copy of the
template into a project (project.py); Copier runs it. Nothing is written if a
check fails.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

from scaffold.edits import BACKEND_EDITS, WEB_EDITS
from scaffold.names import InvalidNameError, ModuleNames
from scaffold.project import InitProjectError, Project, init_project
from scaffold.render import RenderedFile, render_tree
from scaffold.wiring import MissingMarkerError, plan_edits

REPOSITORY_ROOT = Path(__file__).resolve().parents[2]


class ConflictError(ValueError):
    """Something the new module would create already exists."""


def _grep(root: Path, pattern: str, glob: str) -> list[Path]:
    compiled = re.compile(pattern)
    return [path for path in sorted(root.glob(glob)) if compiled.search(path.read_text())]


def check_conflicts(root: Path, names: ModuleNames, *, with_web: bool) -> None:
    tokens = names.tokens()
    taken_paths = [root / "src/api" / names.module, root / "tests" / names.module]
    if with_web:
        taken_paths += [
            root / "web/src/features" / tokens["module_kebab"],
            root / "web/src/routes" / tokens["entities_kebab"],
        ]
    problems = [f"{path.relative_to(root)} already exists" for path in taken_paths if path.exists()]
    for clash, pattern, glob in (
        (
            f"table {names.entities!r}",
            rf'Table\(\s*"{names.entities}"',
            "src/api/*/adapters/orm.py",
        ),
        (f"class {tokens['Entity']}", rf"class {tokens['Entity']}\b", "src/api/*/domain/models.py"),
        (
            f"URL /{tokens['entities_kebab']}",
            rf'prefix="/{tokens["entities_kebab"]}"',
            "src/api/*/entrypoints/api.py",
        ),
    ):
        problems += [
            f"{clash} is already used in {path.relative_to(root)}"
            for path in _grep(root, pattern, glob)
        ]
    if problems:
        raise ConflictError("; ".join(problems))


def new_module(root: Path, names: ModuleNames) -> list[Path]:
    """Writes the module and its wiring; returns every path written."""
    with_web = (root / "web/package.json").exists()
    check_conflicts(root, names, with_web=with_web)

    tokens = names.tokens()
    created: list[RenderedFile] = render_tree("backend", tokens)
    edits = list(BACKEND_EDITS)
    if with_web:
        created += render_tree("web", tokens)
        edits += WEB_EDITS
    edited = plan_edits(root, edits, tokens)  # raises before anything is written

    for rendered in created:
        destination = root / rendered.path
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(rendered.content)
    for path, content in edited.items():
        path.write_text(content)
    return [root / rendered.path for rendered in created] + list(edited)


def main(arguments: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m scaffold")
    commands = parser.add_subparsers(dest="command", required=True)
    new_module_parser = commands.add_parser("new-module", help="add a business module")
    new_module_parser.add_argument("module", help="snake_case package name, e.g. bookings")
    new_module_parser.add_argument("entity", help="snake_case aggregate name, e.g. reservation")
    new_module_parser.add_argument("--plural", help="the entity's plural, when not entity + s")
    new_module_parser.add_argument("--root", type=Path, default=REPOSITORY_ROOT)
    init_project_parser = commands.add_parser("init-project", help="make this copy a project")
    init_project_parser.add_argument("--name", required=True, help="as people read it: My App")
    init_project_parser.add_argument("--slug", required=True, help="kebab-case: my-app")
    init_project_parser.add_argument("--description", required=True, help="one line")
    init_project_parser.add_argument(
        "--web", action=argparse.BooleanOptionalAction, default=True, help="keep web/"
    )
    init_project_parser.add_argument("--root", type=Path, default=REPOSITORY_ROOT)
    parsed = parser.parse_args(arguments)

    if parsed.command == "init-project":
        try:
            project = Project(parsed.name, parsed.slug, parsed.description, with_web=parsed.web)
            changed = init_project(parsed.root, project)
        except InitProjectError as error:
            print(f"init-project: {error}", file=sys.stderr)
            return 1
        print(f"init-project: {project.name}, {len(changed)} paths changed")
        return 0

    try:
        names = ModuleNames.parse(parsed.module, parsed.entity, parsed.plural)
        written = new_module(parsed.root, names)
    except (InvalidNameError, ConflictError, MissingMarkerError) as error:
        print(f"new-module: {error}", file=sys.stderr)
        return 1

    for path in written:
        print(f"  wrote {path.relative_to(parsed.root)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
