"""How a module declares the events it handles.

Each module's ``entrypoints/event_handlers.py`` holds one ``EventHandlers``,
and ``@events.handle(SomeEvent)`` subscribes a handler in one of two shapes:

- **inline**: ``async (event, unit_of_work) -> None``. Postgres work only,
  through that unit of work only. Its work and eventing's record that it ran
  commit together, so it takes effect once.
- **deferred**: a pure ``(event) -> command | None``; eventing runs the command
  through ``runs`` in a transaction of its own. Anything outside Postgres, or
  too slow for one transaction, is deferred, and its command handler must be
  safe to run twice.

Which transport carries the event (procrastinate today) is eventing's concern,
not the module's.
"""

from __future__ import annotations

import inspect
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from typing import Any

from api.shared.domain.events import Event, declaring_module, is_public
from api.shared.infrastructure.unit_of_work import AbstractUnitOfWork

type InlineHandler = Callable[[Any, AbstractUnitOfWork], Awaitable[None]]
type DeferredHandler = Callable[[Any], Any]
type CommandRunner = Callable[[Any, AbstractUnitOfWork], Awaitable[object]]


class PrivateEventError(TypeError):
    """A module subscribed to another module's private event."""


@dataclass(frozen=True, slots=True)
class Subscription:
    """One consumer module's handler of one event."""

    consumer: str
    event_type: type[Event]

    def __post_init__(self) -> None:
        owner = declaring_module(self.event_type)
        if owner is not None and owner != self.consumer and not is_public(self.event_type):
            raise PrivateEventError(
                f"{self.consumer} handles {owner}'s private event {self.event_type.__name__}:"
                f" move it to {owner}'s domain/events/public.py first"
            )

    @property
    def name(self) -> str:
        """Named for the consumer, not the handler function, so renaming one moves nothing."""
        return f"{self.event_type.name}--{self.consumer}"


@dataclass(frozen=True, slots=True)
class InlineSubscription(Subscription):
    handler: InlineHandler


@dataclass(frozen=True, slots=True)
class DeferredSubscription(Subscription):
    handler: DeferredHandler
    runs: CommandRunner


class EventHandlers:
    """One consumer module's subscriptions, collected by the composition root."""

    def __init__(self, *, consumer: str) -> None:
        self.consumer = consumer
        self.subscriptions: list[Subscription] = []

    def handle(
        self,
        event_type: type[Event],
        *,
        deferred: bool = False,
        runs: CommandRunner | None = None,
    ) -> Callable[[Callable[..., Any]], Callable[..., Any]]:
        """Subscribe the decorated function; ``runs`` is a deferred handler's command handler."""
        if any(existing.event_type is event_type for existing in self.subscriptions):
            raise TypeError(f"{self.consumer} already handles {event_type.name}")

        def decorator(handler: Callable[..., Any]) -> Callable[..., Any]:
            self.subscriptions.append(self._subscription(event_type, handler, deferred, runs))
            return handler

        return decorator

    def _subscription(
        self,
        event_type: type[Event],
        handler: Callable[..., Any],
        deferred: bool,
        runs: CommandRunner | None,
    ) -> Subscription:
        if not deferred:
            if runs is not None:
                raise TypeError("`runs` is only for a deferred handler")
            if not inspect.iscoroutinefunction(handler):
                raise TypeError(f"{_label(handler)}: an inline handler is async")
            return InlineSubscription(self.consumer, event_type, handler)
        if runs is None:
            raise TypeError(f"{_label(handler)}: a deferred handler needs `runs`")
        if inspect.iscoroutinefunction(handler):
            raise TypeError(f"{_label(handler)}: a deferred handler is a pure, sync function")
        return DeferredSubscription(self.consumer, event_type, handler, runs)


def _label(handler: Callable[..., Any]) -> str:
    return getattr(handler, "__qualname__", repr(handler))
