"""scaffold.project: the template's identity becomes the project's, blocks go, and web/ and
eventing optionally."""

from __future__ import annotations

import shutil
from pathlib import Path

import pytest

from scaffold.__main__ import new_module
from scaffold.names import ModuleNames
from scaffold.project import (
    EVENTING_PATHS,
    MARKER,
    SKIPPED_DIRECTORIES,
    InitProjectError,
    Project,
    init_project,
    main,
    plan,
    prune_lock,
    strip_blocks,
)
from tests.architecture.modules import SOURCE_ROOT

REPOSITORY_ROOT = SOURCE_ROOT.parents[1]
PROJECT = Project("Shelf Life", "shelf-life", "Tracks what is in the pantry.")


def _project(*, with_web: bool = True, with_eventing: bool = True) -> Project:
    return Project(
        PROJECT.name,
        PROJECT.slug,
        PROJECT.description,
        with_web=with_web,
        with_eventing=with_eventing,
    )


def _lines(*lines: str) -> str:
    return "".join(f"{line}\n" for line in lines)


class TestStripBlocks:
    TEXT = _lines(
        "a",
        "# [web-only]",
        "b",
        "# [/web-only]",
        "<!-- [template-only] -->",
        "c",
        "<!-- [/template-only] -->",
        "    # [eventing-only]",
        "e",
        "    # [/eventing-only]",
        "d",
    )

    def test_keeps_a_kept_block_without_its_markers(self) -> None:
        result = strip_blocks(self.TEXT, keep=frozenset({"web-only"}), path="f")

        assert result == _lines("a", "b", "d")

    def test_keeps_an_eventing_block_with_eventing(self) -> None:
        result = strip_blocks(self.TEXT, keep=frozenset({"eventing-only"}), path="f")

        assert result == _lines("a", "e", "d")

    def test_drops_every_other_block(self) -> None:
        assert strip_blocks(self.TEXT, keep=frozenset(), path="f") == _lines("a", "d")

    def test_blocks_nest(self) -> None:
        text = _lines(
            "# [web-only]", "a", "# [eventing-only]", "b", "# [/eventing-only]", "# [/web-only]"
        )

        assert strip_blocks(text, keep=frozenset({"web-only"}), path="f") == _lines("a")
        assert strip_blocks(text, keep=frozenset({"eventing-only"}), path="f") == ""

    @pytest.mark.parametrize(
        "text",
        [
            _lines("# [web-only]", "x"),
            _lines("x", "# [/web-only]"),
            _lines("# [web-only]", "// [/template-only]"),
        ],
        ids=["unclosed", "unopened", "mismatched"],
    )
    def test_unbalanced_markers_are_an_error(self, text: str) -> None:
        with pytest.raises(InitProjectError):
            strip_blocks(text, keep=frozenset(), path="f")

    def test_a_marker_inside_other_text_is_not_one(self) -> None:
        text = _lines('    "# [web-only]",')

        assert strip_blocks(text, keep=frozenset(), path="f") == text


class TestProject:
    def test_database_is_the_slug_in_snake_case(self) -> None:
        assert PROJECT.database == "shelf_life"

    @pytest.mark.parametrize("slug", ["Shelf", "shelf_life", "shelf--life", "-shelf", ""])
    def test_rejects_a_slug_that_is_not_kebab_case(self, slug: str) -> None:
        with pytest.raises(InitProjectError):
            Project("Shelf", slug, "x")


@pytest.mark.parametrize("with_eventing", [True, False], ids=["with-eventing", "without-eventing"])
@pytest.mark.parametrize("with_web", [True, False], ids=["with-web", "without-web"])
def test_the_template_is_in_the_shape_init_project_expects(
    with_web: bool, with_eventing: bool
) -> None:
    """GIVEN this repository WHEN planning a project THEN every identity text is found
    once, every block is balanced and uv.lock prunes. Fails when a template edit moves one."""
    plan(REPOSITORY_ROOT, _project(with_web=with_web, with_eventing=with_eventing))


LOCK = _lines(
    "version = 1",
    "",
    "[[package]]",
    'name = "app"',
    'source = { virtual = "." }',
    "dependencies = [",
    '    { name = "fastapi" },',
    '    { name = "queue" },',
    "]",
    "",
    "[package.metadata]",
    "requires-dist = [",
    '    { name = "fastapi", specifier = ">=1" },',
    '    { name = "queue", specifier = ">=3" },',
    "]",
    "",
    "[[package]]",
    'name = "fastapi"',
    "dependencies = [",
    '    { name = "typing-extensions" },',
    "]",
    "",
    "[[package]]",
    'name = "queue"',
    "dependencies = [",
    '    { name = "cron" },',
    '    { name = "typing-extensions" },',
    "]",
    "",
    "[[package]]",
    'name = "cron"',
    "",
    "[[package]]",
    'name = "typing-extensions"',
)


class TestPruneLock:
    def test_the_dependency_and_what_only_it_needed_go(self) -> None:
        """GIVEN queue, and cron which only it needs WHEN queue is pruned THEN both go,
        and typing-extensions, which fastapi needs too, stays."""
        pruned = prune_lock(LOCK, root="app", dependency="queue")

        assert pruned == _lines(
            "version = 1",
            "",
            "[[package]]",
            'name = "app"',
            'source = { virtual = "." }',
            "dependencies = [",
            '    { name = "fastapi" },',
            "]",
            "",
            "[package.metadata]",
            "requires-dist = [",
            '    { name = "fastapi", specifier = ">=1" },',
            "]",
            "",
            "[[package]]",
            'name = "fastapi"',
            "dependencies = [",
            '    { name = "typing-extensions" },',
            "]",
            "",
            "[[package]]",
            'name = "typing-extensions"',
        )

    def test_a_dependency_the_root_lacks_is_an_error(self) -> None:
        with pytest.raises(InitProjectError):
            prune_lock(LOCK, root="app", dependency="celery")


def _copy_of_the_template(destination: Path) -> Path:
    shutil.copytree(
        REPOSITORY_ROOT, destination, ignore=shutil.ignore_patterns(*SKIPPED_DIRECTORIES)
    )
    return destination


def _marked_files(root: Path) -> list[str]:
    return [
        str(path.relative_to(root))
        for path in root.rglob("*")
        if path.is_file()
        and path.suffix in {".md", ".py", ".toml", ".yml", ".ts", ".tsx", ""}
        and any(MARKER.match(line) for line in path.read_text(errors="ignore").splitlines())
    ]


class TestInitProject:
    @pytest.fixture
    def root(self, tmp_path: Path) -> Path:
        return _copy_of_the_template(tmp_path / "project")

    def test_the_project_takes_its_identity(self, root: Path) -> None:
        init_project(root, PROJECT)

        assert 'name = "shelf-life"' in (root / "pyproject.toml").read_text()
        assert 'title="Shelf Life"' in (root / "src/api/entrypoints/main.py").read_text()
        assert (
            (root / "README.md")
            .read_text()
            .startswith("# Shelf Life\n\nTracks what is in the pantry.\n")
        )
        assert "PG_DATABASE=shelf_life" in (root / ".env.tpl").read_text()
        assert '"name": "shelf-life"' in (root / "web/package.json").read_text()
        assert _marked_files(root) == []
        assert not (root / "src/scaffold/project.py").exists()

    def test_without_web_nothing_of_it_is_left(self, root: Path) -> None:
        init_project(root, _project(with_web=False))

        assert not (root / "web").exists()
        assert not (root / "src/scaffold/templates/web").exists()
        assert not list((root / ".claude/rules").glob("web-*"))
        justfile = (root / "justfile").read_text()
        assert "pnpm" not in justfile
        assert "check: lint lint-imports test\n" in justfile

    def test_without_eventing_nothing_of_it_is_left(self, root: Path) -> None:
        init_project(root, _project(with_eventing=False))

        assert [path for path in EVENTING_PATHS if (root / path).exists()] == []
        assert "procrastinate" not in (root / "uv.lock").read_text()
        pyproject = (root / "pyproject.toml").read_text()
        assert '"procrastinate>=' not in pyproject
        assert "api.eventing" not in pyproject
        mentions = [
            str(path.relative_to(root))
            for path in sorted((root / "src").rglob("*.py"))
            if "api.eventing" in path.read_text() or "procrastinate" in path.read_text()
        ]
        assert mentions == []
        assert "tasks-schema" not in (root / "justfile").read_text()
        assert "EVENTING_" not in (root / ".env.tpl").read_text()
        assert _marked_files(root) == []

    def test_without_eventing_a_new_module_has_no_event_handlers(self, root: Path) -> None:
        """GIVEN a project without eventing WHEN a module is generated THEN it records its
        events but has no event_handlers.py, and nothing lists one."""
        init_project(root, _project(with_web=False, with_eventing=False))

        written = new_module(root, ModuleNames.parse("lending", "loan"))

        assert (root / "src/api/lending/domain/events/_private.py").exists()
        assert not (root / "src/api/lending/entrypoints/event_handlers.py").exists()
        assert all("event_handlers" not in path.read_text() for path in written)


def test_the_command_refuses_a_bad_slug_without_writing(tmp_path: Path) -> None:
    exit_code = main(
        ["--name", "X", "--slug", "Not_Kebab", "--description", "x", "--root", str(tmp_path)]
    )

    assert exit_code == 1
    assert list(tmp_path.iterdir()) == []
