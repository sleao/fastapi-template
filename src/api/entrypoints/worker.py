"""The task worker on its own: ``python -m api.entrypoints.worker`` (``just worker``).

Run it with ``EVENTING_WORKER=off`` on the API, to keep handlers off the API's
CPU, or to scale the two apart.
"""

from __future__ import annotations

import asyncio
import logging

from api.entrypoints.runtime import bind_eventing
from api.shared.infrastructure.database import register_all_orm_mappings
from api.shared.infrastructure.session import DatabaseConfig, DatabaseSessionManager
from api.shared.infrastructure.tasks import task_app


async def run_worker() -> None:  # pragma: no cover
    register_all_orm_mappings()
    session_manager = DatabaseSessionManager(DatabaseConfig())
    bind_eventing(session_manager)
    try:
        async with task_app.open_async():
            await task_app.run_worker_async(install_signal_handlers=True)
    finally:
        await session_manager.close()


if __name__ == "__main__":  # pragma: no cover
    logging.basicConfig(level=logging.INFO)
    asyncio.run(run_worker())
