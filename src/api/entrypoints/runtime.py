"""What a process needs before it runs tasks: the database, and eventing bound to it.

Shared by the API's lifespan and the standalone worker, so both run the same
handlers against the same wiring.
"""

from __future__ import annotations

import asyncio
import contextlib
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from api.entrypoints.eventing import build_subscription_catalog
from api.entrypoints.unit_of_work import unit_of_work_factory
from api.eventing.adapters.procrastinate_transport import ProcrastinateTransport
from api.eventing.entrypoints.tasks import EventingRuntime, bind_runtime
from api.eventing.settings import EventingSettings, WorkerMode
from api.shared.infrastructure.session import DatabaseSessionManager
from api.shared.infrastructure.tasks import task_app


def bind_eventing(session_manager: DatabaseSessionManager) -> None:
    bind_runtime(
        EventingRuntime(
            unit_of_work_factory=unit_of_work_factory(session_manager.sessionmaker),
            catalog=build_subscription_catalog(),
            transport=ProcrastinateTransport(task_app),
        )
    )


@asynccontextmanager
async def run_eventing(
    session_manager: DatabaseSessionManager,
) -> AsyncIterator[None]:  # pragma: no cover
    """For the API: eventing bound, the task queue open and, unless
    ``EVENTING_WORKER=off``, a task worker in the same process."""
    bind_eventing(session_manager)
    async with task_app.open_async():
        if EventingSettings().worker is not WorkerMode.IN_PROCESS:
            yield
            return
        # Cancelling it shuts the worker down gracefully; uvicorn owns the signals.
        worker = asyncio.create_task(task_app.run_worker_async(install_signal_handlers=False))
        try:
            yield
        finally:
            worker.cancel()
            with contextlib.suppress(asyncio.CancelledError):
                await worker
