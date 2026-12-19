"""scaffold.project: the template's identity becomes the project's, blocks go, web/ optionally."""

from __future__ import annotations

import shutil
from pathlib import Path

import pytest

from scaffold.project import (
    MARKER,
    SKIPPED_DIRECTORIES,
    InitProjectError,
    Project,
    init_project,
    main,
    plan,
    strip_blocks,
)
from tests.architecture.modules import SOURCE_ROOT

REPOSITORY_ROOT = SOURCE_ROOT.parents[1]
PROJECT = Project("Shelf Life", "shelf-life", "Tracks what is in the pantry.")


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
        "d",
    )

    def test_keeps_a_kept_block_without_its_markers(self) -> None:
        result = strip_blocks(self.TEXT, keep=frozenset({"web-only"}), path="f")

        assert result == _lines("a", "b", "d")

    def test_drops_every_other_block(self) -> None:
        assert strip_blocks(self.TEXT, keep=frozenset(), path="f") == _lines("a", "d")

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


@pytest.mark.parametrize("with_web", [True, False], ids=["with-web", "without-web"])
def test_the_template_is_in_the_shape_init_project_expects(with_web: bool) -> None:
    """GIVEN this repository WHEN planning a project THEN every identity text is found
    once and every block is balanced. Fails when a template edit moves one."""
    plan(
        REPOSITORY_ROOT, Project(PROJECT.name, PROJECT.slug, PROJECT.description, with_web=with_web)
    )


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
        init_project(root, Project(PROJECT.name, PROJECT.slug, PROJECT.description, with_web=False))

        assert not (root / "web").exists()
        assert not (root / "src/scaffold/templates/web").exists()
        assert not list((root / ".claude/rules").glob("web-*"))
        justfile = (root / "justfile").read_text()
        assert "pnpm" not in justfile
        assert "check: lint lint-imports test\n" in justfile


def test_the_command_refuses_a_bad_slug_without_writing(tmp_path: Path) -> None:
    exit_code = main(
        ["--name", "X", "--slug", "Not_Kebab", "--description", "x", "--root", str(tmp_path)]
    )

    assert exit_code == 1
    assert list(tmp_path.iterdir()) == []
