"""The API's lifespan: what the app holds open while it serves requests."""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import AsyncExitStack, asynccontextmanager

from fastapi import FastAPI

# [eventing-only]
from api.entrypoints.runtime import run_eventing

# [/eventing-only]
from api.entrypoints.unit_of_work import unit_of_work_factory
from api.shared.infrastructure.dependencies import get_db_config
from api.shared.infrastructure.session import DatabaseSessionManager


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:  # pragma: no cover
    # Closed in reverse order: what runs on the database stops before it closes.
    async with AsyncExitStack() as resources:
        session_manager = DatabaseSessionManager(get_db_config())
        resources.push_async_callback(session_manager.close)
        app.state.pg_session_manager = session_manager
        app.state.pg_sessionmaker = session_manager.sessionmaker
        app.state.unit_of_work_factory = unit_of_work_factory(session_manager.sessionmaker)
        # [eventing-only]
        # The task queue, and a worker unless EVENTING_WORKER=off.
        await resources.enter_async_context(run_eventing(session_manager))
        # [/eventing-only]
        yield
