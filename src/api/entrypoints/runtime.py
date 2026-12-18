"""What a process needs before it runs tasks: the database, and eventing bound to it.

Shared by the API's lifespan and the standalone worker, so both run the same
handlers against the same wiring.
"""

from __future__ import annotations

from api.entrypoints.eventing import build_subscription_catalog
from api.eventing.adapters.procrastinate_transport import ProcrastinateTransport
from api.eventing.entrypoints.tasks import EventingRuntime, bind_runtime
from api.shared.infrastructure.session import DatabaseSessionManager
from api.shared.infrastructure.tasks import task_app
from api.shared.infrastructure.unit_of_work import SqlAlchemyUnitOfWork


def bind_eventing(session_manager: DatabaseSessionManager) -> None:
    sessionmaker = session_manager.sessionmaker
    bind_runtime(
        EventingRuntime(
            unit_of_work_factory=lambda: SqlAlchemyUnitOfWork(sessionmaker),
            catalog=build_subscription_catalog(),
            transport=ProcrastinateTransport(task_app),
        )
    )
