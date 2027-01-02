# Architecture

A **modular-monolith** FastAPI application in the **cosmic-python**
(Ports & Adapters + service layer + domain events) style. One deployable, many
independent modules; the boundaries between them are enforced by tooling, not
convention.

## Why this shape

- **Modules over layers.** Code that changes together lives together. A feature
  touches one module's `domain → adapters → service_layer → entrypoints` stack,
  not four top-level `models/`, `schemas/`, `routers/` folders.
- **A monolith you could split later.** Modules only touch each other through a
  narrow public façade, so a module can be extracted into its own service with
  minimal surgery — the seams already exist.
- **Enforced, not hoped-for.** `import-linter` contracts + `tests/architecture/`
  fail the build when a boundary is crossed. The architecture can't quietly rot.

## The layers (within each module)

```
entrypoints  →  service_layer  →  adapters  →  domain  ←  settings
```

| Layer           | Knows about                       | Never imports                                    |
| --------------- | --------------------------------- | ------------------------------------------------ |
| `domain`        | pure Python                       | `fastapi`, `sqlalchemy`, `pydantic`, `starlette` |
| `adapters`      | `domain`, `shared.infrastructure` | `service_layer`, `entrypoints`                   |
| `service_layer` | `domain`, `adapters`, the façade  | `fastapi`, `AsyncSession`                        |
| `entrypoints`   | everything below                  | —                                                |

- **domain** — framework-free dataclasses (`models.py`), commands, events,
  errors, enums. Aggregates carry behaviour (`Invoice.settle()`); they are
  pure, not anemic. Mapped entities are mutable/unslotted (SQLAlchemy hydrates
  them in place); commands and events are frozen + slotted.
- **adapters** — `orm.py` maps domain dataclasses to tables _imperatively_
  (`mapper_registry.map_imperatively`), so the domain class never imports
  SQLAlchemy. `repositories.py` returns domain entities, not rows.
- **service_layer** — handlers shaped `(command, unit_of_work) -> result`
  (writes) or `(params, unit_of_work) -> result` (reads). Orchestration only;
  raises `DomainError`, never `HTTPException`.
- **entrypoints** — the only place HTTP exists. Thin routers, request/response
  schemas, FastAPI dependencies, module settings and, with eventing, the
  module's event handlers.

## The public façade

Cross-module calls go through exactly these paths:

```python
api.<other>.service_layer.queries        # reads
api.<other>.service_layer.commands       # writes
api.<other>.domain.events.public         # events other modules may handle
api.<other>.domain.commands
api.<other>.domain.errors
```

Everything else is forbidden. Take a hypothetical `shipping.dispatch_shipment` that
may only ship a settled invoice. It calls
`api.billing.service_layer.queries.get_invoice` (façade) under the _same_ UoW,
and honours billing's rule by reading the returned aggregate's `is_settled`
**property**, so it never imports billing's status enum or models. When you're
tempted to import a sibling's internals, expose a query handler or a domain
property instead.

## The Unit of Work

`SqlAlchemyUnitOfWork` (`shared/infrastructure/unit_of_work.py`) is the Postgres
transaction boundary and the registry of every module's repositories on a
single session. It is **depth-counted**: `async with unit_of_work:` is
reentrant, and only the outermost block commits. This lets a handler compose
other handlers — including across modules — under one atomic transaction:

```python
async with unit_of_work:                              # depth 1, opens session
    invoice = await get_invoice(invoice_id, unit_of_work)  # depth 2 in/out, no commit
    shipment = await unit_of_work.shipping_shipments.add(...)
    await unit_of_work.commit()                        # records intent
# outermost __aexit__ -> single COMMIT (or ROLLBACK on exception)
```

`tests/integration/test_unit_of_work_composition.py` holds this to the real
`SqlAlchemyUnitOfWork`: a failure after the inner handler's commit undoes both.

Repositories are typed against their abstract bases on `AbstractUnitOfWork`, so
tests substitute `FakeUnitOfWork` (`tests/fakes.py`) with in-memory repos and no
database. Service-layer and REST tests are written as `given`/`when`/`then`
steps over it (`tests/steps.py`, and each module's `tests/<module>/steps.py`).

## Events

Handlers append events to `unit_of_work.collected_events`. The UoW's commit
hands them to its **publishers** (`EventPublisher` in
`shared/infrastructure/unit_of_work.py`), inside the same transaction and just
before it commits; a publisher that raises undoes the change. The composition
root picks the publishers once, in `api/entrypoints/unit_of_work.py`
(`EVENT_PUBLISHERS`), and every unit of work the app opens, for a request or a
task, comes from its `unit_of_work_factory`. The UoW itself knows no
publisher, and a module never calls one: it appends and commits.

A module keeps its events in `domain/events/`: `public.py` for the ones another
module handles (a versioned contract, the only events the façade lets other
modules import) and `_private.py` for its own. An event starts private, and is
named as a fact (`InvoiceSettled`) with a unique `name` and a
`schema_version`. In tests, `FakeUnitOfWork.published_events` holds what its
commits published.

<!-- [eventing-only] -->
Here eventing's publisher (`record_in_outbox`) writes them to the
`eventing_outbox` table, so an event exists exactly when its change does.
After the commit, the `eventing` module relays them to a transport
(procrastinate today, behind the `EventTransport` port) and delivers each to
every consumer's handler, at least once, recording what each consumer handled
and what failed. Modules declare handlers in `entrypoints/event_handlers.py`
with `EventHandlers(consumer=...)` and `@events.handle(Event)`, inline
(Postgres work in the delivery's transaction) or deferred (a pure
`event -> command`).

Routes need nothing to deliver events: committing is enough. The full design,
the handler rules and how to swap the transport are in `docs/eventing.md`.
<!-- [/eventing-only] -->

A project made without eventing has no publisher: nothing subscribes to an
event, so the commit drops them. `copier update --trust --data
include_eventing=true` adds eventing later, and the events modules already
record start reaching handlers with no change to the modules (README,
"Adding eventing later").

## Errors → HTTP

The service layer raises `DomainError` subclasses (`NotFoundError`,
`ForbiddenError`, `ConflictError`, `ValidationError`). `create_app()` registers
one translator per base class; subclasses inherit dispatch, so
`InvoiceNotFoundError(NotFoundError)` returns 404 with no extra wiring. Any
`DomainError` may attach a `payload` dict (e.g. `{"code": "duplicate_number"}`)
merged into the body for a stable machine-readable code.

## The contracts (`pyproject.toml` → `[tool.importlinter]`)

1. **Independence** — the business modules don't import each other except via
   the façade (and a small set of documented system-wiring carve-outs: the UoW
   importing repos, `register_all_orm_mappings` importing each `orm.py`, the
   composition root importing routers/handlers). Only `domain.events.public`
   crosses modules; `domain/events/_private.py` stays its module's own.
2. **Layers** — `entrypoints > service_layer > adapters > domain > settings`,
   over every package under `api/` (`containers = ["api.*"]`, each layer
   optional, so it holds before the first module exists). That a module has
   nothing outside its layers is `tests/architecture/test_module_layout.py`.
3. **Domain is pure Python** — `domain/` can't import `fastapi`, `sqlalchemy`,
   `pydantic`, `starlette`.
4. **Service layer is framework-free** — `service_layer/` can't import `fastapi`,
   `starlette` or `procrastinate`.
5. **Business modules don't know the task queue** — no business module may
   import `procrastinate` (or, with eventing, the shared task app), so swapping
   the transport touches only `eventing`. It holds without eventing too, so a
   module is listed in it from the start.

`just new-module` adds each module to every contract that lists modules. With
no business module yet, contracts 1, 4 and 5 have little or nothing to check;
import-linter warns that the façade carve-outs match no import until a module
uses them.

`tests/architecture/` backs these with runtime checks (`lint-imports` passes,
no ORM tokens in `domain/`, UoW wiring present, routers mounted, event
visibility and handlers gathered, settings prefixes). `just lint-imports` +
`just arch-test` are the gates.

## ORM registration

Business tables are mapped imperatively in each module's `adapters/orm.py`.
`register_all_orm_mappings()` (`shared/infrastructure/database.py`) imports every
`orm.py` so the `map_imperatively(...)` side effects register against the shared
`mapper_registry`. Both `create_app()` and Alembic `migrations/env.py` call it,
so autogenerate sees every table. `just new-module` adds a module's line.

## Authentication seam

`shared/infrastructure/auth.py::get_current_user` is the single place to wire
your auth provider; it returns a `UserIdentity`. The shipped implementation is a
permissive **dev stub** (any bearer token → a fixed identity) so the template
runs out of the box — replace it before shipping. For resource-level
authorization, add a module `entrypoints/dependencies.py` resource loader and a
`require(...)`-style dependency in the route's `dependencies=[...]`.
