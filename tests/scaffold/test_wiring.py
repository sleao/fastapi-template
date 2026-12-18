"""Inserting at markers and after the __future__ import; refusing before writing."""

from __future__ import annotations

from pathlib import Path

import pytest

from scaffold.__main__ import ConflictError, new_module
from scaffold.names import ModuleNames
from scaffold.wiring import (
    MarkerInsertion,
    MissingMarkerError,
    insert_at_marker,
    insert_top_import,
    plan_edits,
)


class TestInsertAtMarker:
    def test_inserts_above_the_marker_at_its_indentation(self) -> None:
        text = "items = [\n    'a',\n    # [new-module:items]\n]\n"

        result = insert_at_marker(text, "items", "'b',", path="list.py")

        assert result == "items = [\n    'a',\n    'b',\n    # [new-module:items]\n]\n"

    def test_keeps_blank_lines_blank(self) -> None:
        result = insert_at_marker("    # [new-module:x]\n", "x", "a = 1\n\n", path="f.py")

        assert result == "    a = 1\n\n    # [new-module:x]\n"

    @pytest.mark.parametrize("text", ["no marker\n", "# [new-module:x]\n# [new-module:x]\n"])
    def test_needs_exactly_one_marker(self, text: str) -> None:
        with pytest.raises(MissingMarkerError):
            insert_at_marker(text, "x", "a = 1", path="f.py")


class TestInsertTopImport:
    def test_goes_right_after_the_future_import(self) -> None:
        text = '"""Doc."""\n\nfrom __future__ import annotations\n\nimport os\n'

        result = insert_top_import(text, "import sys", path="f.py")

        assert (
            result
            == '"""Doc."""\n\nfrom __future__ import annotations\n\nimport sys\n\nimport os\n'
        )


class TestNothingIsWrittenOnFailure:
    def test_a_missing_marker_leaves_every_file_untouched(self, tmp_path: Path) -> None:
        """GIVEN one file with its marker and one without WHEN planning THEN an error,
        and the file that had its marker is unchanged."""
        (tmp_path / "good.py").write_text("# [new-module:good]\n")
        (tmp_path / "bad.py").write_text("nothing here\n")
        edits = [MarkerInsertion("good.py", "good", "x = 1"), MarkerInsertion("bad.py", "bad", "y")]

        with pytest.raises(MissingMarkerError):
            plan_edits(tmp_path, edits, {})

        assert (tmp_path / "good.py").read_text() == "# [new-module:good]\n"

    def test_an_existing_module_is_a_conflict(self, tmp_path: Path) -> None:
        (tmp_path / "src/api/bookings").mkdir(parents=True)

        with pytest.raises(ConflictError, match="src/api/bookings already exists"):
            new_module(tmp_path, ModuleNames.parse("bookings", "reservation"))
