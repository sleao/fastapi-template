"""Shared FastAPI dependency providers.

App/DB configs, the DB session, the shared HTTPX client and the request-scoped
Unit of Work live here; the lifespan is the composition root's
(``api.entrypoints.lifespan``). Module-specific repository factories
live in each module's ``entrypoints/dependencies.py``; the UoW dependency is
shared because every module's routes use it.
"""

from __future__ import annotations

from collections.abc import AsyncGenerator
from functools import lru_cache
from typing import Annotated, TypeAlias

from fastapi import Depends, Request
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from api.shared.infrastructure.session import DatabaseConfig
from api.shared.infrastructure.unit_of_work import AbstractUnitOfWork
from api.shared.settings import Config


# ── Configs ──
@lru_cache
def get_db_config() -> DatabaseConfig:  # pragma: no cover
    return DatabaseConfig()


@lru_cache
def get_app_config() -> Config:  # pragma: no cover
    return Config()


# ── HTTPX ──
async def get_httpx_session() -> AsyncGenerator[AsyncClient, None]:  # pragma: no cover
    async with AsyncClient() as client:
        yield client


# ── DB session (raw — for reads outside a UoW) ──
async def get_db_session(
    request: Request,
) -> AsyncGenerator[AsyncSession, None]:  # pragma: no cover
    async with request.app.state.pg_session_manager.session() as session:
        yield session


# ── Unit of Work (the primary transactional entry point for handlers) ──
def get_pg_sessionmaker(request: Request) -> "async_sessionmaker[AsyncSession]":
    """Return the request app's published ``async_sessionmaker``."""
    return request.app.state.pg_sessionmaker


def get_unit_of_work(request: Request) -> AbstractUnitOfWork:  # pragma: no cover
    """A fresh unit of work from the factory the lifespan published."""
    return request.app.state.unit_of_work_factory()


HttpxSessionDep: TypeAlias = Annotated[AsyncClient, Depends(get_httpx_session)]
DbSessionDep: TypeAlias = Annotated[AsyncSession, Depends(get_db_session)]
AppConfigDep: TypeAlias = Annotated[Config, Depends(get_app_config)]
DbConfigDep: TypeAlias = Annotated[DatabaseConfig, Depends(get_db_config)]
UnitOfWorkDep: TypeAlias = Annotated[AbstractUnitOfWork, Depends(get_unit_of_work)]
