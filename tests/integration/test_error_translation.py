"""The four DomainError → HTTP translators, exercised end-to-end.

The errors are declared here the way a module declares its own in
``domain/errors.py``: a subclass of a shared base, dispatched by that base.
"""

from __future__ import annotations

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from api.entrypoints._error_handlers import register_domain_error_handlers
from api.shared.domain.errors import ConflictError, ForbiddenError, NotFoundError, ValidationError


class InvoiceNotFoundError(NotFoundError):
    pass


class InvoiceLockedError(ForbiddenError):
    pass


class DuplicateInvoiceNumberError(ConflictError):
    def __init__(self, number: str) -> None:
        super().__init__(f"invoice number {number} is taken")
        self.payload = {"code": "duplicate_invoice_number"}


class NegativeTotalError(ValidationError):
    pass


def _app_raising(exception: Exception) -> TestClient:
    app = FastAPI()
    register_domain_error_handlers(app)

    @app.get("/boom")
    async def boom() -> None:
        raise exception

    return TestClient(app)


@pytest.mark.parametrize(
    ("exception", "status_code"),
    [
        (InvoiceNotFoundError("no such invoice"), 404),
        (InvoiceLockedError("invoice is locked"), 403),
        (DuplicateInvoiceNumberError("INV-1"), 409),
        (NegativeTotalError("total is negative"), 422),
    ],
    ids=["not-found", "forbidden", "conflict", "validation"],
)
def test_a_module_error_maps_through_its_base(exception: Exception, status_code: int) -> None:
    response = _app_raising(exception).get("/boom")

    assert response.status_code == status_code
    assert response.json()["detail"] == str(exception)


def test_an_error_payload_is_merged_into_the_body() -> None:
    response = _app_raising(DuplicateInvoiceNumberError("INV-1")).get("/boom")

    assert response.json()["code"] == "duplicate_invoice_number"
