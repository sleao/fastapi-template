"""Root settings aggregation.

Composes the app-wide ``Config`` with each module's settings so a single object
gives the whole runtime configuration. Each module keeps its own
``settings.py`` with a distinct env prefix; this just gathers them.
"""

from __future__ import annotations

from functools import lru_cache

# [eventing-only]
from api.eventing.settings import EventingSettings

# [/eventing-only]
from api.shared.settings import Config


# [new-module:settings]
# [eventing-only]
@lru_cache
def get_eventing_settings() -> EventingSettings:  # pragma: no cover
    return EventingSettings()


# [/eventing-only]


@lru_cache
def get_root_config() -> Config:  # pragma: no cover
    return Config()
