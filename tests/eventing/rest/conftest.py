"""REST tests: ``when`` sends requests to eventing's router, on the scenario's transport."""

from __future__ import annotations

from collections.abc import AsyncIterator

import pytest
import pytest_asyncio
from httpx import AsyncClient

from api.eventing.entrypoints.api import router as eventing_router
from api.eventing.entrypoints.dependencies import get_event_transport
from tests.eventing.steps import EventingHttpWhen, EventingScenario
from tests.steps import serve


@pytest_asyncio.fixture
async def client(scenario: EventingScenario) -> AsyncIterator[AsyncClient]:
    overrides = {get_event_transport: lambda: scenario.transport}
    async with serve(scenario, eventing_router, overrides=overrides) as client:
        yield client


@pytest.fixture
def when(scenario: EventingScenario, client: AsyncClient) -> EventingHttpWhen:
    return EventingHttpWhen(scenario)
