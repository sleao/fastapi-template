"""Shared test fixtures.

- ``scenario``: one test's ``Scenario`` (``tests/steps.py``), which a module's
  ``given``, ``when`` and ``then`` fixtures share: the in-memory unit of work
  (no database), what the last step returned or raised, the REST client. At
  the end it fails the test if a domain error went unchecked.
- ``session_factory``: sessions over an in-memory SQLite database with every
  module's tables created from the shared metadata, for a real
  ``SqlAlchemyUnitOfWork`` with zero Docker/Postgres setup.
- ``db_session``: one session from it, for adapter tests.
"""

from __future__ import annotations

from collections.abc import AsyncGenerator, Iterator

import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import StaticPool

from api.shared.infrastructure.database import mapper_registry, register_all_orm_mappings
from tests.steps import Scenario


@pytest.fixture
def scenario() -> Iterator[Scenario]:
    scenario = Scenario()
    yield scenario
    scenario.verify()


@pytest_asyncio.fixture
async def session_factory() -> AsyncGenerator[async_sessionmaker[AsyncSession], None]:
    register_all_orm_mappings()
    engine = create_async_engine(
        "sqlite+aiosqlite:///:memory:",
        poolclass=StaticPool,
        connect_args={"check_same_thread": False},
    )
    async with engine.begin() as connection:
        await connection.run_sync(mapper_registry.metadata.create_all)

    yield async_sessionmaker(engine, expire_on_commit=False)

    await engine.dispose()


@pytest_asyncio.fixture
async def db_session(
    session_factory: async_sessionmaker[AsyncSession],
) -> AsyncGenerator[AsyncSession, None]:
    async with session_factory() as session:
        yield session
