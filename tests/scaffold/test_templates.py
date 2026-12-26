"""The templates render completely, and every wiring marker is in place."""

from __future__ import annotations

import pytest

from scaffold.edits import BACKEND_EDITS, EVENTING_EDITS, WEB_EDITS
from scaffold.names import ModuleNames
from scaffold.render import TEMPLATES_ROOT, TOKEN, UnknownTokenError, render_tree, substitute
from scaffold.wiring import MarkerInsertion, marker_comment
from tests.architecture.modules import SOURCE_ROOT

REPOSITORY_ROOT = SOURCE_ROOT.parents[1]
TOKENS = ModuleNames.parse("stock_control", "stock_item").tokens()


@pytest.mark.parametrize(
    "tree", sorted(path.name for path in TEMPLATES_ROOT.iterdir() if path.is_dir())
)
def test_every_template_renders_without_leftover_tokens(tree: str) -> None:
    """GIVEN the templates WHEN rendered THEN no [[token]] survives, in paths or contents."""
    for rendered in render_tree(tree, TOKENS):
        assert not TOKEN.search(str(rendered.path)), rendered.path
        assert not TOKEN.search(rendered.content), f"{rendered.path} keeps a [[token]]"


def test_an_unknown_token_is_an_error() -> None:
    with pytest.raises(UnknownTokenError):
        substitute("class [[Enitty]]", TOKENS)


@pytest.mark.parametrize(
    "edit",
    [
        edit
        for edit in BACKEND_EDITS + EVENTING_EDITS + WEB_EDITS
        if isinstance(edit, MarkerInsertion)
    ],
    ids=lambda edit: f"{edit.path}:{edit.slot}",
)
def test_every_marker_the_generator_needs_is_in_place(edit: MarkerInsertion) -> None:
    """A wiring file must keep its [new-module:<slot>] comment, once, or
    `just new-module` can't connect the next module there."""
    text = (REPOSITORY_ROOT / edit.path).read_text()
    assert text.count(marker_comment(edit.slot)) == 1
