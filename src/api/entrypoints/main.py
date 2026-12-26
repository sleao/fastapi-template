"""Composition root for the FastAPI application.

``create_app()`` is the single place the whole app is wired:

1. ``register_all_orm_mappings()`` — load every module's imperative mappings
   before any DB session opens.
2. mount each module's router,
3. register the ``DomainError`` → HTTP translators and the request context,
4. the lifespan (``api.entrypoints.lifespan``) opens the database and publishes
   the unit of work factory (``api.entrypoints.unit_of_work``).

``just new-module`` adds a module's ``include_router`` line here; the
architecture tests assert it.
"""

from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from api.entrypoints._error_handlers import register_domain_error_handlers
from api.entrypoints._request_context import register_request_context
from api.entrypoints.lifespan import lifespan

# [eventing-only]
from api.eventing.entrypoints.api import router as eventing_router

# [/eventing-only]
from api.shared.infrastructure.database import register_all_orm_mappings
from api.shared.infrastructure.dependencies import get_app_config

# Tighten this for your deployment. Localhost any-port is convenient in dev.
ALLOWED_ORIGINS = r"http://localhost:\d+"


def create_app() -> FastAPI:
    register_all_orm_mappings()
    config = get_app_config()

    app = FastAPI(
        title="FastAPI Domain Template",
        description="A modular-monolith FastAPI app in the cosmic-python layout.",
        root_path="/api/v1",
        docs_url=config.docs_url,
        lifespan=lifespan,
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origin_regex=ALLOWED_ORIGINS,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
        expose_headers=["X-Correlation-ID"],
    )

    # Map shared domain errors to HTTP. Module subclasses inherit dispatch.
    register_domain_error_handlers(app)
    register_request_context(app)

    # Mount module routers.
    # [new-module:routers]
    # [eventing-only]
    app.include_router(eventing_router)
    # [/eventing-only]

    @app.get("/healthcheck", tags=["meta"])
    def healthcheck() -> dict[str, str]:
        return {"status": "ok"}

    return app
