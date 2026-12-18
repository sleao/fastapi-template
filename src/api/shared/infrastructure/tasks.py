"""The task queue background work runs on: procrastinate, over the app's own Postgres.

One ``App`` for the whole process. Its connector reads ``PG_*`` now but opens
its pool only at ``open_async()``, in the lifespan or the worker. Procrastinate
connects through psycopg with a pool of its own, so it can't take part in a
unit of work's transaction: what must commit with a change goes through the
eventing outbox, never straight onto the queue.
"""

from __future__ import annotations

from procrastinate import App, PsycopgConnector

from api.shared.infrastructure.session import DatabaseConfig

task_app = App(connector=PsycopgConnector(conninfo=DatabaseConfig().psycopg_conninfo))
