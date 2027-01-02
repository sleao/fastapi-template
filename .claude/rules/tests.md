---
paths:
  - "tests/**"
  - "src/scaffold/templates/backend/tests/**"
---

# Tests — given, when, then as code

Service-layer and REST tests take the `given`, `when` and `then` fixtures and
read as their own specification; there is no GIVEN-WHEN-THEN docstring:

```python
class TestCancellingReservations:
    async def test_an_already_cancelled_one_cannot_be_cancelled_again(self, given, when, then):
        reservation = given.a_reservation(status=ReservationStatus.CANCELLED)

        await when.the_reservation_is_cancelled(reservation)

        then.it_fails_with(ReservationAlreadyCancelledError)
```

- **Where things go.** `tests/steps.py` is the base every module shares.
  `tests/<module>/steps.py` is the module's vocabulary: `<Module>Given`,
  `<Module>When` (service layer), `<Module>HttpWhen` (routes), `<Module>Then`
  and its assertion objects. `tests/<module>/conftest.py` makes the fixtures;
  `tests/<module>/rest/conftest.py` serves the router (`serve()`) and swaps
  `when` for `<Module>HttpWhen`, with the same step names.
- **`given`** is synchronous and only puts state in the fake unit of work:
  build with `tests/factory.py`, store with the fake repository's `seed()`.
  Name the state (`a_deleted_reservation()`, `an_unknown_reservation()`),
  don't pass flags the reader must decode.
- **`when`** is asynchronous and does one thing: a service-layer handler
  through `self._capture(...)`, or a request through `self._request(...)`. It
  returns what the handler returned. `_capture` keeps a `DomainError` in the
  scenario; anything else still raises, so wrap it in `pytest.raises`.
- **`then`** is synchronous and asserts. Read state back through the fake
  (`find()`, or `find_including_deleted()` to tell a soft delete from a
  missing row), not the object the test holds. Return an assertion object to
  chain (`then.the_reservation(reservation).is_named("A").is_cancelled()`).
  The base gives `it_fails_with`, `the_result_is`, `an_event_was_published`
  (exactly one, matching the fields given, returned), `no_event_was_published`
  and `the_response_is(status)` (`.with_body(...)`, `.body`).
- **A domain error must be stated.** One no `then.it_fails_with(...)` checks
  fails the next `then` or `when` step, or the test at its end.
  In REST tests a domain error is already a response: state its status
  (`then.the_response_is(404)`), not `it_fails_with`.
- **Asserts in `steps.py` report their values**: `tests/__init__.py` asks
  pytest to rewrite every `steps.py` under `tests/`. A step can use a bare
  `assert stored.name == name`.
- **Steps are domain words**, in full (`the_reservation_is_cancelled`, never
  `cancel_res`); a `when` and an `HttpWhen` step for the same action share a
  name. Add a step when a second test needs it; until then an `assert` on
  `scenario` state in the test is fine.
- **Where steps don't help, write plain arrange-act-assert**: domain model
  tests (call the method, assert), adapter tests on SQLite (`db_session`),
  architecture tests, and machinery tests with their own doubles (the unit of
  work, the error translators, the generator). Name the test for what holds.
- A suite that needs more state than the shared `Scenario` subclasses it and
  overrides the `scenario` fixture (`tests/eventing/steps.py`'s
  `EventingScenario` adds the transport and the handlers).
