"""The steps base itself: errors kept and checked, events, responses."""

from __future__ import annotations

from collections.abc import AsyncIterator

import pytest
import pytest_asyncio
from fastapi import APIRouter
from httpx import AsyncClient

from api.shared.domain.errors import ConflictError, NotFoundError
from api.shared.infrastructure.auth import CurrentUserDep
from tests.events import FollowUpRecorded, ThingHappened
from tests.factory import create_thing_happened
from tests.steps import Given, HttpWhen, Scenario, Then, UncheckedDomainError, When, serve


class ThingNotFoundError(NotFoundError):
    pass


class ProbeWhen(When):
    """A ``when`` vocabulary for the tests: an action that succeeds, fails or commits."""

    async def the_thing_is_found(self) -> str | None:
        return await self._capture(self._found())

    async def the_thing_is_missing(self) -> None:
        await self._capture(self._missing(ThingNotFoundError("no thing")))

    async def it_crashes(self) -> None:
        await self._capture(self._missing(RuntimeError("not a domain error")))

    async def events_are_committed(self, *events: object) -> None:
        async with self._unit_of_work:
            self._unit_of_work.collected_events.extend(events)
            await self._unit_of_work.commit()

    @staticmethod
    async def _found() -> str:
        return "the thing"

    @staticmethod
    async def _missing(error: Exception) -> None:
        raise error


@pytest.fixture
def given(scenario: Scenario) -> Given:
    return Given(scenario)


@pytest.fixture
def when(scenario: Scenario) -> ProbeWhen:
    return ProbeWhen(scenario)


@pytest.fixture
def then(scenario: Scenario) -> Then:
    return Then(scenario)


class TestWhenAStepFails:
    async def test_the_result_is_kept(self, when: ProbeWhen, scenario: Scenario) -> None:
        result = await when.the_thing_is_found()

        assert result == scenario.result == "the thing"

    async def test_a_domain_error_is_kept_for_then(self, when: ProbeWhen, then: Then) -> None:
        await when.the_thing_is_missing()

        error = then.it_fails_with(NotFoundError)
        assert str(error) == "no thing"

    async def test_any_other_error_propagates(self, when: ProbeWhen) -> None:
        with pytest.raises(RuntimeError):
            await when.it_crashes()

    async def test_expecting_an_error_after_a_success_fails(
        self, when: ProbeWhen, then: Then
    ) -> None:
        await when.the_thing_is_found()

        with pytest.raises(AssertionError, match="the when step succeeded"):
            then.it_fails_with(ThingNotFoundError)

    async def test_expecting_another_error_fails(self, when: ProbeWhen, then: Then) -> None:
        await when.the_thing_is_missing()

        with pytest.raises(AssertionError, match="got ThingNotFoundError"):
            then.it_fails_with(ConflictError)


class TestAnUncheckedError:
    async def test_fails_the_next_then_step(self, when: ProbeWhen, then: Then) -> None:
        await when.the_thing_is_missing()

        with pytest.raises(UncheckedDomainError, match="ThingNotFoundError"):
            then.no_event_was_published()

    async def test_fails_the_next_when_step(self, when: ProbeWhen) -> None:
        await when.the_thing_is_missing()

        with pytest.raises(UncheckedDomainError):
            await when.the_thing_is_found()

    async def test_fails_the_test_at_its_end(self) -> None:
        scenario = Scenario()
        await ProbeWhen(scenario).the_thing_is_missing()

        with pytest.raises(UncheckedDomainError) as failure:
            scenario.verify()

        assert isinstance(failure.value.__cause__, ThingNotFoundError)

    async def test_is_reported_once(self) -> None:
        scenario = Scenario()
        await ProbeWhen(scenario).the_thing_is_missing()
        with pytest.raises(UncheckedDomainError):
            scenario.verify()

        scenario.verify()

    async def test_a_checked_error_lets_the_test_go_on(self, when: ProbeWhen, then: Then) -> None:
        await when.the_thing_is_missing()
        then.it_fails_with(ThingNotFoundError)

        await when.the_thing_is_found()

        then.no_event_was_published()


class TestEvents:
    async def test_the_one_matching_event_is_returned(self, when: ProbeWhen, then: Then) -> None:
        happened = create_thing_happened()

        await when.events_are_committed(happened, FollowUpRecorded(thing_id=happened.thing_id))

        assert then.an_event_was_published(ThingHappened, thing_id=happened.thing_id) is happened

    async def test_fields_that_do_not_match_fail(self, when: ProbeWhen, then: Then) -> None:
        await when.events_are_committed(create_thing_happened(note="first"))

        with pytest.raises(AssertionError, match="expected one ThingHappened"):
            then.an_event_was_published(ThingHappened, note="second")

    async def test_two_of_a_kind_are_not_one(self, when: ProbeWhen, then: Then) -> None:
        await when.events_are_committed(create_thing_happened(), create_thing_happened())

        with pytest.raises(AssertionError, match="got 2"):
            then.an_event_was_published(ThingHappened)

    async def test_no_event_fails_once_one_is_published(self, when: ProbeWhen, then: Then) -> None:
        await when.events_are_committed(create_thing_happened())

        with pytest.raises(AssertionError, match="ThingHappened"):
            then.no_event_was_published()


probe_router = APIRouter()


@probe_router.get("/things/{thing_id}")
async def read_thing(thing_id: str, user: CurrentUserDep) -> dict:
    if thing_id == "missing":
        raise ThingNotFoundError("no thing")
    return {"id": thing_id, "owner": {"email": user.email, "active": True}}


class ProbeHttpWhen(HttpWhen):
    async def the_thing_is_read(self, thing_id: str) -> None:
        await self._request("GET", f"/things/{thing_id}")


@pytest_asyncio.fixture
async def client(scenario: Scenario) -> AsyncIterator[AsyncClient]:
    async with serve(scenario, probe_router) as client:
        yield client


@pytest.fixture
def http_when(scenario: Scenario, client: AsyncClient) -> ProbeHttpWhen:
    return ProbeHttpWhen(scenario)


class TestResponses:
    async def test_the_body_is_checked_by_the_keys_given(
        self, http_when: ProbeHttpWhen, then: Then, scenario: Scenario
    ) -> None:
        await http_when.the_thing_is_read("one")

        then.the_response_is(200).with_body(id="one", owner={"email": scenario.current_user.email})

    async def test_a_wrong_value_fails(self, http_when: ProbeHttpWhen, then: Then) -> None:
        await http_when.the_thing_is_read("one")

        with pytest.raises(AssertionError, match="body.owner.active is True"):
            then.the_response_is(200).with_body(owner={"active": False})

    async def test_domain_errors_are_translated(self, http_when: ProbeHttpWhen, then: Then) -> None:
        await http_when.the_thing_is_read("missing")

        assert then.the_response_is(404).body["detail"] == "no thing"

    async def test_expecting_a_domain_error_points_to_the_status(
        self, http_when: ProbeHttpWhen, then: Then
    ) -> None:
        await http_when.the_thing_is_read("missing")

        with pytest.raises(AssertionError, match=r"then\.the_response_is"):
            then.it_fails_with(ThingNotFoundError)

    async def test_a_wrong_status_fails_showing_the_body(
        self, http_when: ProbeHttpWhen, then: Then
    ) -> None:
        await http_when.the_thing_is_read("missing")

        with pytest.raises(AssertionError, match="got 404: .*no thing"):
            then.the_response_is(200)

    async def test_nobody_signed_in_is_401(
        self, given: Given, http_when: ProbeHttpWhen, then: Then
    ) -> None:
        given.nobody_is_signed_in()

        await http_when.the_thing_is_read("one")

        then.the_response_is(401)

    def test_nobody_signed_in_needs_a_served_app(self, given: Given) -> None:
        with pytest.raises(RuntimeError, match="REST step"):
            given.nobody_is_signed_in()
