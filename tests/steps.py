"""GIVEN-WHEN-THEN as code: the steps a test is written in.

A test takes three fixtures, ``given``, ``when`` and ``then``, and reads as its
own specification::

    async def test_a_confirmed_reservation_is_cancelled(self, given, when, then):
        reservation = given.a_reservation(status=ReservationStatus.CONFIRMED)

        await when.the_reservation_is_cancelled(reservation)

        then.the_reservation(reservation).is_cancelled()
        then.an_event_was_published(ReservationCancelled)

All three share one ``Scenario`` per test (the ``scenario`` fixture of
``tests/conftest.py``): the in-memory unit of work, what the last ``when``
returned or raised, and for REST tests the client and its last response.
This file holds what every module shares; a module's vocabulary subclasses it
in ``tests/<module>/steps.py``, and ``tests/<module>/conftest.py`` makes the
fixtures from it.

- ``Given`` puts state in the fake unit of work. Synchronous.
- ``When`` acts: calls a service-layer handler through ``_capture``, or the
  API through ``_request``. Asynchronous. A ``DomainError`` is kept in the
  scenario rather than raised, so a test states it with
  ``then.it_fails_with(...)``; any other exception still propagates.
- ``Then`` asserts. Synchronous. A domain error nobody checked fails the test:
  at the first other ``then`` step or the next ``when`` step, or else when the
  test ends.
"""

from __future__ import annotations

from collections.abc import AsyncIterator, Coroutine, Mapping
from contextlib import asynccontextmanager
from dataclasses import dataclass, field
from typing import Any, Self

from fastapi import APIRouter, FastAPI
from httpx import ASGITransport, AsyncClient, Response

from api.entrypoints._error_handlers import register_domain_error_handlers
from api.shared.domain.errors import DomainError
from api.shared.domain.events import Event
from api.shared.entrypoints.schemas import UserIdentity
from api.shared.infrastructure.auth import get_current_user
from api.shared.infrastructure.dependencies import get_unit_of_work
from tests.factory import create_user_identity
from tests.fakes import FakeUnitOfWork


class UncheckedDomainError(AssertionError):
    """A ``when`` step failed with a domain error and no ``then.it_fails_with`` stated it."""


@dataclass
class Scenario:
    """One test's state, shared by its ``given``, ``when`` and ``then``."""

    unit_of_work: FakeUnitOfWork = field(default_factory=FakeUnitOfWork)
    current_user: UserIdentity = field(default_factory=create_user_identity)
    result: Any = None
    error: DomainError | None = None
    error_checked: bool = False
    app: FastAPI | None = None
    client: AsyncClient | None = None
    response: Response | None = None

    def record_error(self, error: DomainError) -> None:
        self.error = error
        self.error_checked = False

    def check_error(self) -> DomainError | None:
        """The error the last ``when`` raised, now stated by the test."""
        self.error_checked = True
        return self.error

    def verify(self) -> None:
        """Fail if a ``when`` step's domain error went unchecked; checking it once is enough."""
        if self.error is not None and not self.error_checked:
            self.error_checked = True
            raise UncheckedDomainError(
                f"the when step failed with {type(self.error).__name__}({self.error}), "
                "and no then.it_fails_with(...) states it"
            ) from self.error


class Steps:
    """What ``Given``, ``When`` and ``Then`` share: the scenario, and its unit of work."""

    def __init__(self, scenario: Scenario) -> None:
        self._scenario = scenario

    @property
    def _unit_of_work(self) -> FakeUnitOfWork:
        return self._scenario.unit_of_work


class Given(Steps):
    def nobody_is_signed_in(self) -> None:
        """Requests carry no bearer token: the real ``get_current_user`` answers them."""
        if self._scenario.app is None:
            raise RuntimeError("nobody_is_signed_in is a REST step: serve() the app first")
        self._scenario.app.dependency_overrides.pop(get_current_user, None)


class When(Steps):
    async def _capture[ResultType](
        self, action: Coroutine[Any, Any, ResultType]
    ) -> ResultType | None:
        """Run a service-layer call; keep its result, or the ``DomainError`` it raises."""
        try:
            self._scenario.verify()
        except UncheckedDomainError:
            action.close()
            raise
        self._scenario.result, self._scenario.error = None, None
        try:
            self._scenario.result = await action
        except DomainError as error:
            self._scenario.record_error(error)
        return self._scenario.result


class HttpWhen(Steps):
    async def _request(self, method: str, url: str, **options: Any) -> Response:
        """Send a request to the app ``serve()`` built; keep the response."""
        if self._scenario.client is None:
            raise RuntimeError("no client: the REST conftest must serve() the app")
        self._scenario.response = await self._scenario.client.request(method, url, **options)
        return self._scenario.response


class Then(Steps):
    """Assertions. Every public step but ``it_fails_with`` first makes sure no domain
    error went unchecked, so a module's steps never need to."""

    def __getattribute__(self, name: str) -> Any:
        if not name.startswith("_") and name != "it_fails_with":
            object.__getattribute__(self, "_scenario").verify()
        return object.__getattribute__(self, name)

    def it_fails_with[ErrorType: DomainError](self, error_type: type[ErrorType]) -> ErrorType:
        error = self._scenario.check_error()
        assert error is not None or self._scenario.response is None, (
            f"expected {error_type.__name__}, but a REST when step answers with a response, "
            "not an error: state its status with then.the_response_is(...)"
        )
        assert error is not None, f"expected {error_type.__name__}, but the when step succeeded"
        assert isinstance(error, error_type), (
            f"expected {error_type.__name__}, got {type(error).__name__}({error})"
        )
        return error

    def the_result_is(self, expected: Any) -> None:
        """What the last ``when`` step returned."""
        assert self._scenario.result == expected, (
            f"the when step returned {self._scenario.result!r}, expected {expected!r}"
        )

    def an_event_was_published[EventType: Event](
        self, event_type: type[EventType], **fields: Any
    ) -> EventType:
        """Exactly one committed ``event_type`` whose ``fields`` match; returned."""
        published = self._unit_of_work.published_events
        matching = [
            event
            for event in published
            if isinstance(event, event_type)
            and all(getattr(event, name) == value for name, value in fields.items())
        ]
        assert len(matching) == 1, (
            f"expected one {event_type.__name__} matching {fields}, "
            f"got {len(matching)} among {[type(event).__name__ for event in published]}"
        )
        return matching[0]

    def no_event_was_published(self) -> None:
        published = self._unit_of_work.published_events
        assert published == [], (
            f"expected no event, got {[type(event).__name__ for event in published]}"
        )

    def the_response_is(self, status_code: int) -> ResponseAssertion:
        response = self._scenario.response
        assert response is not None, "no request was sent"
        assert response.status_code == status_code, (
            f"expected {status_code}, got {response.status_code}: {response.text}"
        )
        return ResponseAssertion(response)


class ResponseAssertion:
    """The last response, once its status is right: its JSON body, and checks on it."""

    def __init__(self, response: Response) -> None:
        self.response = response

    @property
    def body(self) -> Any:
        return self.response.json()

    def with_body(self, **expected: Any) -> Self:
        """The body holds these keys (camelCase, as on the wire) with these values; a dict
        value is checked the same way, so ``meta={"total": 1}`` ignores meta's other keys."""
        _assert_contains(self.body, expected, path="body")
        return self


def _assert_contains(actual: Any, expected: Mapping[str, Any], *, path: str) -> None:
    assert isinstance(actual, dict), f"{path} is not an object: {actual!r}"
    for key, value in expected.items():
        assert key in actual, f"{path} has no {key!r}: {actual!r}"
        if isinstance(value, Mapping):
            _assert_contains(actual[key], value, path=f"{path}.{key}")
        else:
            assert actual[key] == value, f"{path}.{key} is {actual[key]!r}, expected {value!r}"


@asynccontextmanager
async def serve(
    scenario: Scenario,
    *routers: APIRouter,
    overrides: Mapping[Any, Any] | None = None,
) -> AsyncIterator[AsyncClient]:
    """An app with ``routers`` on the scenario's unit of work and user, and a client to it.

    Domain errors are translated as in production; add a route's other
    dependencies in ``overrides`` (``{get_event_transport: lambda: transport}``).
    """
    app = FastAPI()
    register_domain_error_handlers(app)
    for router in routers:
        app.include_router(router)
    app.dependency_overrides[get_unit_of_work] = lambda: scenario.unit_of_work
    app.dependency_overrides[get_current_user] = lambda: scenario.current_user
    app.dependency_overrides.update(overrides or {})
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        scenario.app, scenario.client = app, client
        yield client
