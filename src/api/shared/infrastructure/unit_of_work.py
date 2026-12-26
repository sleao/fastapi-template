"""Unit of Work — depth-counted Postgres transaction boundary + repo registry.

Composition pattern: an outer handler enters ``async with unit_of_work:``,
calls inner handlers (which may also use ``async with``), and only the
outermost ``commit()`` actually flushes. Inner handlers can call
``unit_of_work.commit()`` defensively (in case they're called standalone)
without breaking the outer transaction — ``commit()`` only records intent; the
actual flush happens on the outermost ``__aexit__``. Same shape for
``rollback()``.

The commit hands ``collected_events`` to the unit of work's ``publishers``
inside the same transaction, just before it commits (``EventPublisher``). The
composition root picks them (``api.entrypoints.unit_of_work``): eventing's
writes the events to its outbox, so an event exists exactly when its change
does. With no publisher nothing subscribes to an event, and the commit drops
them.

This is the **Postgres** transaction boundary. The UoW holds one session and
exposes every module's repositories as attributes (``<module>_<entities>``),
all bound to that single session, so a handler that spans modules commits
atomically.

Repositories are typed against their **abstract** bases here so test code can
substitute fakes (``tests/fakes.py``).
``SqlAlchemyUnitOfWork`` populates the concrete implementations in ``_enter``.
"""

from __future__ import annotations

from abc import abstractmethod
from collections.abc import Awaitable, Callable, Sequence
from contextlib import AbstractAsyncContextManager
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

    # [eventing-only]
    from api.eventing.adapters.repositories import (
        AbstractFailureRepository,
        AbstractOutboxRepository,
        AbstractProcessedRepository,
    )

    # [/eventing-only]
    from api.shared.domain.events import Event
    # [new-module:uow-type-imports]

#: Receives a commit's events inside its transaction, before it commits. It
#: works through the unit of work it is given and never commits; raising undoes
#: the change.
type EventPublisher = Callable[["AbstractUnitOfWork", Sequence["Event"]], Awaitable[None]]


class AbstractUnitOfWork(AbstractAsyncContextManager["AbstractUnitOfWork"]):
    """Depth-counted Postgres transaction boundary shared across modules.

    Only the outermost ``__aexit__`` calls ``_commit`` / ``_rollback`` /
    ``_close``; inner ``commit()`` calls just record intent so atomicity holds
    across composed handlers.
    """

    collected_events: list["Event"]
    publishers: Sequence[EventPublisher] = ()
    _depth: int = 0
    _commit_requested: bool = False
    # [eventing-only]

    # ── Eventing: the outbox, and what each consumer handled or failed to ──
    eventing_outbox: "AbstractOutboxRepository"
    eventing_processed: "AbstractProcessedRepository"
    eventing_failures: "AbstractFailureRepository"
    # [/eventing-only]

    # ── Module repositories (one attribute per module aggregate) ──
    # [new-module:uow-slots]

    async def __aenter__(self) -> "AbstractUnitOfWork":
        if self._depth == 0:
            # ``_enter`` may raise (e.g. session connect failure); only
            # increment ``_depth`` after a successful entry so a botched enter
            # leaves the UoW clean for retry.
            await self._enter()
            self._commit_requested = False
        self._depth += 1
        return self

    async def __aexit__(self, exception_type, exception, traceback) -> None:
        self._depth -= 1
        if self._depth != 0:
            return
        try:
            if exception_type is not None:
                await self._rollback()
            elif self._commit_requested:
                await self._commit()
        finally:
            # ``_close`` always runs — even if commit/rollback raised — so the
            # session is never leaked.
            await self._close()

    async def commit(self) -> None:
        """Record intent to commit; the flush happens at the outermost exit."""
        self._commit_requested = True

    async def rollback(self) -> None:
        """Cancel any pending commit; flush a rollback at the outermost exit."""
        self._commit_requested = False
        if self._depth == 1:
            await self._rollback()

    async def _publish_collected_events(self) -> None:
        """Hand this commit's events to every publisher, still inside its transaction."""
        for publish in self.publishers:
            await publish(self, self.collected_events)

    @abstractmethod
    async def _enter(self) -> None: ...

    @abstractmethod
    async def _commit(self) -> None: ...

    @abstractmethod
    async def _rollback(self) -> None: ...

    @abstractmethod
    async def _close(self) -> None: ...


class SqlAlchemyUnitOfWork(AbstractUnitOfWork):
    """Postgres-backed UoW bound to the app's async session factory."""

    def __init__(
        self,
        session_factory: "async_sessionmaker[AsyncSession]",
        *,
        publishers: Sequence[EventPublisher],
    ) -> None:
        self._session_factory = session_factory
        self.publishers = tuple(publishers)
        self._depth = 0

    async def _enter(self) -> None:
        # Local imports keep the import graph clean: the shared kernel must not
        # drag in module-specific adapters until a request actually opens a UoW.
        # (This edge is a documented import-linter carve-out — see pyproject.)
        # [new-module:uow-imports]
        # [eventing-only]

        # Eventing's repositories: the outbox, what each consumer handled, the failures.
        from api.eventing.adapters.repositories import (
            SqlAlchemyFailureRepository,
            SqlAlchemyOutboxRepository,
            SqlAlchemyProcessedRepository,
        )
        # [/eventing-only]

        self._session = self._session_factory()
        self.collected_events = []
        # [new-module:uow-repositories]
        # [eventing-only]
        self.eventing_outbox = SqlAlchemyOutboxRepository(self._session)
        self.eventing_processed = SqlAlchemyProcessedRepository(self._session)
        self.eventing_failures = SqlAlchemyFailureRepository(self._session)
        # [/eventing-only]

    async def _commit(self) -> None:
        # The publishers write with the change; one that fails raises here,
        # before the commit, so the change is undone with it.
        await self._publish_collected_events()
        await self._session.commit()
        self.collected_events.clear()

    async def _rollback(self) -> None:
        self.collected_events.clear()
        await self._session.rollback()

    async def _close(self) -> None:
        await self._session.close()
