"""Each module's settings uses its own ``<MODULE>_`` env prefix.

Keeps module configuration namespaced so env vars never collide across modules.
"""

from __future__ import annotations

import importlib

import pytest
from pydantic_settings import BaseSettings

from tests.architecture.modules import modules_with


@pytest.mark.parametrize("module", modules_with("settings.py"))
def test_settings_env_prefix(module: str) -> None:
    settings_module = importlib.import_module(f"api.{module}.settings")
    settings_classes = [
        value
        for value in vars(settings_module).values()
        if isinstance(value, type)
        and issubclass(value, BaseSettings)
        and value.__module__ == settings_module.__name__
    ]
    assert settings_classes, f"api.{module}.settings defines no BaseSettings"
    for settings_class in settings_classes:
        assert settings_class.model_config["env_prefix"] == f"{module.upper()}_"
