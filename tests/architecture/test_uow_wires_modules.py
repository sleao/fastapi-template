"""The SqlAlchemyUnitOfWork wires every module's repositories.

If ``_enter`` misses a module's repository, handlers that reach
``unit_of_work.<module>_*`` break at runtime; this catches it at test time.
"""

from __future__ import annotations

import ast
import inspect

import pytest

from api.shared.infrastructure.unit_of_work import SqlAlchemyUnitOfWork
from tests.architecture.modules import SOURCE_ROOT, modules_with

ENTER_SOURCE = inspect.getsource(SqlAlchemyUnitOfWork._enter)


def _sqlalchemy_repository_classes(module: str) -> list[str]:
    tree = ast.parse((SOURCE_ROOT / module / "adapters" / "repositories.py").read_text())
    return [
        node.name
        for node in tree.body
        if isinstance(node, ast.ClassDef) and node.name.startswith("SqlAlchemy")
    ]


@pytest.mark.parametrize("module", modules_with("adapters/repositories.py"))
def test_uow_enter_wires_the_module_repositories(module: str) -> None:
    assert f"self.{module}_" in ENTER_SOURCE, f"UoW._enter sets no self.{module}_* repository"
    for repository_class in _sqlalchemy_repository_classes(module):
        assert repository_class in ENTER_SOURCE, f"UoW._enter never builds {repository_class}"
