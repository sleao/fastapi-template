"""The API's lifespan: the database, the task queue and, unless
``EVENTING_WORKER=off``, a task worker in the same process."""

from __future__ import annotations

import asyncio
import contextlib
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from api.entrypoints.runtime import bind_eventing
from api.eventing.settings import EventingSettings, WorkerMode
from api.shared.infrastructure.dependencies import get_db_config
from api.shared.infrastructure.session import DatabaseSessionManager
from api.shared.infrastructure.tasks import task_app


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:  # pragma: no cover
    session_manager = DatabaseSessionManager(get_db_config())
    app.state.pg_session_manager = session_manager
    app.state.pg_sessionmaker = session_manager.sessionmaker
    bind_eventing(session_manager)
    try:
        async with task_app.open_async():
            worker = _start_worker() if EventingSettings().worker is WorkerMode.IN_PROCESS else None
            try:
                yield
            finally:
                if worker is not None:
                    worker.cancel()
                    with contextlib.suppress(asyncio.CancelledError):
                        await worker
    finally:
        await session_manager.close()


def _start_worker() -> asyncio.Task[None]:  # pragma: no cover
    # Cancelling it shuts the worker down gracefully; uvicorn owns the signals.
    return asyncio.create_task(task_app.run_worker_async(install_signal_handlers=False))
