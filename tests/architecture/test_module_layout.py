"""A module holds its layers and nothing else.

The import-linter layers contract (2) says how the layers may import each
other, over every package under ``api/``; this says a business module has no
package or file outside them, which that contract's ``exhaustive`` would need a
hand-kept list of modules for.
"""

from __future__ import annotations

import pytest

from tests.architecture.modules import MODULES, SOURCE_ROOT

LAYERS = frozenset({"entrypoints", "service_layer", "adapters", "domain", "settings"})


@pytest.mark.parametrize("module", MODULES)
def test_a_module_has_only_its_layers(module: str) -> None:
    entries = {
        path.stem if path.suffix == ".py" else path.name
        for path in (SOURCE_ROOT / module).iterdir()
        if path.name not in {"__init__.py", "__pycache__"}
    }
    assert entries <= LAYERS, f"api.{module} has {sorted(entries - LAYERS)} outside its layers"
