"""Eventing's ``given``, ``when`` and ``then``, on an ``EventingScenario``.

``when`` calls eventing's service layer here; ``rest/conftest.py`` swaps it
for requests to ``/eventing/failures``.
"""

from __future__ import annotations

from collections.abc import Iterator

import pytest

from tests.eventing.steps import EventingGiven, EventingScenario, EventingThen, EventingWhen


@pytest.fixture
def scenario() -> Iterator[EventingScenario]:
    scenario = EventingScenario()
    yield scenario
    scenario.verify()


@pytest.fixture
def given(scenario: EventingScenario) -> EventingGiven:
    return EventingGiven(scenario)


@pytest.fixture
def when(scenario: EventingScenario) -> EventingWhen:
    return EventingWhen(scenario)


@pytest.fixture
def then(scenario: EventingScenario) -> EventingThen:
    return EventingThen(scenario)
