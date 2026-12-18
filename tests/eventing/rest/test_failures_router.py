"""Router tests for ``/eventing/failures``."""

from __future__ import annotations

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from api.entrypoints._error_handlers import register_domain_error_handlers
from api.eventing.domain.models import Attempt, EventFailure, FailureCause
from api.eventing.entrypoints.api import router as eventing_router
from api.eventing.entrypoints.dependencies import get_event_transport
from api.shared.infrastructure.auth import get_current_user
from api.shared.infrastructure.dependencies import get_unit_of_work
from tests.factory import create_delivery, create_user_identity
from tests.fakes import FakeTransport, FakeUnitOfWork


@pytest.fixture
def unit_of_work() -> FakeUnitOfWork:
    return FakeUnitOfWork()


@pytest.fixture
def transport() -> FakeTransport:
    return FakeTransport()


@pytest.fixture
def dead_letter(unit_of_work: FakeUnitOfWork) -> EventFailure:
    failure = EventFailure.of(create_delivery())
    failure.record(
        FailureCause(error_type="X", description="boom"), Attempt(number=1, max_attempts=1)
    )
    unit_of_work.eventing_failures.failures.append(failure)
    return failure


@pytest.fixture
def client(unit_of_work: FakeUnitOfWork, transport: FakeTransport) -> TestClient:
    app = FastAPI()
    register_domain_error_handlers(app)
    app.include_router(eventing_router)
    app.dependency_overrides[get_unit_of_work] = lambda: unit_of_work
    app.dependency_overrides[get_event_transport] = lambda: transport
    app.dependency_overrides[get_current_user] = lambda: create_user_identity()
    return TestClient(app)


class TestFailures:
    def test_lists_dead_letters(self, client: TestClient, dead_letter: EventFailure) -> None:
        response = client.get("/eventing/failures", params={"status": "dead"})

        assert response.status_code == 200
        [item] = response.json()["items"]
        assert item["id"] == str(dead_letter.id)
        assert item["eventName"] == "tests.thing_happened"

    def test_redeliver(
        self, client: TestClient, dead_letter: EventFailure, transport: FakeTransport
    ) -> None:
        response = client.post(f"/eventing/failures/{dead_letter.id}/redeliver")

        assert response.status_code == 200
        assert response.json()["status"] == "redelivering"
        assert len(transport.published) == 1

    def test_redelivering_twice_is_a_conflict_only_once_settled(
        self, client: TestClient, dead_letter: EventFailure
    ) -> None:
        client.post(f"/eventing/failures/{dead_letter.id}/discard", json={"reason": "by hand"})

        response = client.post(f"/eventing/failures/{dead_letter.id}/redeliver")

        assert response.status_code == 409

    def test_discard_needs_a_reason(self, client: TestClient, dead_letter: EventFailure) -> None:
        response = client.post(f"/eventing/failures/{dead_letter.id}/discard", json={"reason": ""})

        assert response.status_code == 422
