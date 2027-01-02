This file provides guidance to Claude Code (claude.ai/code) and other AI agents
working in this repository. These instructions OVERRIDE default behavior.

A modular-monolith FastAPI app in the **cosmic-python** layout. Business
modules are generated (`just new-module`) and talk to each other only through a
public façade. The architecture is enforced by tooling (`import-linter` +
`tests/architecture/`), so the rules below are checkable, not just advisory.

<!-- [web-only] -->
The React frontend in `web/` is laid out the same way, one feature per backend
module, with its boundaries checked by `dependency-cruiser`.
<!-- [/web-only] -->

<!-- [template-only] -->
## This repository is a Copier template

Projects are made from it with `copier copy --trust gh:sleao/fastapi-template
<dir>` (`copier.yml`). Every file is copied as is, then
`python -m scaffold.project` (`src/scaffold/project.py`) gives the copy its
identity, then deletes itself: the exact texts it replaces are listed there. Lines between
`[template-only]` markers (like this section) leave every project; lines
between `[web-only]` markers leave a project made without `web/`, and lines
between `[eventing-only]` markers one made without eventing
(`include_eventing=false`), which also loses the paths in `EVENTING_PATHS`
and procrastinate from `uv.lock`. Keep every block balanced and on lines of
its own, and never inside a Markdown table. In a file `just new-module` edits,
put eventing's lines *after* the `[new-module:<slot>]` marker (generated lines
go before it), so `copier update` can add eventing to a project that has
modules without a conflict; where they are imports, open the block with a
blank line and a comment, so the merge stays ruff-formatted.
`just template-check` makes a project with `web/` and eventing, one with
neither, and one with `web/` but no eventing that then adds it with `copier
update`, and runs every gate in each; `.github/workflows/template.yml` runs
it, and projects don't get that workflow. Commit before running it: Copier
renders the committed template.

It ships no business module, so it stays a project with zero of them: every
gate must pass empty, after one `just new-module`, and after two, with
eventing and without.
<!-- [/template-only] -->

## Hard Rules

**Git:** Never commit directly to `main`/`master`. Always work on a feature branch.

**Naming:** Use full, descriptive identifiers everywhere — variables, parameters,
loop targets, comprehension binds. No single-letter or abbreviated names (`r`,
`b`, `uow`, `cmd`, `idx`, `cb`, etc.) even in one-liners. Prefer `for row in rows`,
`unit_of_work` over `uow`, `command` over `cmd`. Narrow exceptions: `i`/`j`/`k`
for numeric counters, `x`/`y` for coordinates. Rename short names you encounter
while editing.
<!-- [web-only] -->
Same rule in `web/` (`.map((invoice) => invoice.id)`), where ESLint's
`id-length` enforces it.
<!-- [/web-only] -->

**Imports:** All imports go at module top-level — never inside a function or
method body. The one sanctioned exception is the deferred imports in
`SqlAlchemyUnitOfWork._enter` and `register_all_orm_mappings()`, which exist to
break a load-time cycle and are documented `import-linter` carve-outs.

## Commands

Requires: Python 3.14+, `uv`, `just`, Docker (for Postgres).

```
just dev-api            # Run the API locally (hot-reload, :8000, Swagger at /api/v1/docs)
just db                 # Start PostgreSQL 17 (Docker)
just create-migration "msg"  # Autogenerate an Alembic migration
just apply-migration    # Apply pending migrations
just test               # Run the full test suite
just test tests/<module>  # Run one module's tests
just arch-test          # Run tests/architecture/
just lint               # ruff check + format check
just lint-imports       # Run the import-linter contracts
just check              # Every gate (what CI runs)
just new-module <module> <entity>  # Generate a module (see below)
just scaffold-check     # Generate a module in a throwaway copy and run `just check` on it
```

<!-- [eventing-only] -->
Eventing's task queue:

```
just tasks-schema       # Create procrastinate's task-queue tables (once per database)
just worker             # Run the task worker apart (with EVENTING_WORKER=off on the API)
```
<!-- [/eventing-only] -->

<!-- [web-only] -->
`web/` needs Node 22+ and `pnpm`:

```
just install-web        # Install its dependencies
just dev-web            # Frontend dev server (:5173, proxies /api to :8000)
just api-types          # Regenerate web/src/shared/api/schema.gen.ts after an API change
just lint-web           # ESLint + tsc + dependency-cruiser contracts
just test-web           # Vitest
```
<!-- [/web-only] -->

## Architecture

Each business capability is a self-contained **module** with its own
`domain → adapters → service_layer → entrypoints` stack. Modules talk to each
other **only** through a public façade.

**Packages** under `src/api/` besides the business modules:

| Package | Concerns |
| --- | --- |
| `api/shared` | Cross-cutting kernel: UoW, the `Event` envelope, base errors, DB, settings, schemas, auth seam |
| `api/entrypoints` | Composition root (`create_app`), lifespan, the unit of work factory and its event publishers (`unit_of_work.py`), root settings, error handlers |

<!-- [eventing-only] -->
With eventing:

| Package | Concerns |
| --- | --- |
| `api/eventing` | Events between modules: the outbox, the relay, delivery to each consumer's handler, failures and dead letters (`/eventing/failures`) |
| `api/shared/infrastructure` | `subscriptions.py` (`EventHandlers`), `tasks.py` (the procrastinate app) |
| `api/entrypoints` | `eventing.py` (every module's event handlers), `runtime.py` (eventing bound, the task queue, the in-process worker), `worker.py` (the worker on its own) |
<!-- [/eventing-only] -->

**Entry point:** `src/api/entrypoints/main.py::create_app()` is the composition
root. It loads ORM mappings, mounts each module's router and registers the
`DomainError → HTTP` translators; its lifespan opens the database and
publishes the unit of work factory (`api/entrypoints/unit_of_work.py`).
<!-- [eventing-only] -->
With eventing, the lifespan also opens the task queue, binds eventing to every
module's handlers (`api/entrypoints/eventing.py`) and runs the task worker
in-process unless `EVENTING_WORKER=off`.
<!-- [/eventing-only] -->
Base path is `/api/v1`.

**Dependency direction within each module** (enforced; that a module holds
nothing but these layers is `tests/architecture/test_module_layout.py`'s):

```
entrypoints  →  service_layer  →  adapters  →  domain  ←  settings
```

`entrypoints` is the only layer that knows HTTP. `service_layer` never imports
`fastapi` or an `AsyncSession`. `domain` is pure Python — no `fastapi`,
`sqlalchemy`, `pydantic`, or `starlette`.

**Public façade** — the only sanctioned cross-module imports:

```python
# From a hypothetical `shipping` module, reaching a `billing` module:
from api.billing.service_layer.queries import get_invoice       # reads
from api.billing.service_layer.commands import settle_invoice   # writes
from api.billing.domain.events.public import InvoiceSettled     # public events only
from api.billing.domain.commands import SettleInvoice
from api.billing.domain.errors import InvoiceNotFoundError
```

Anything else (`api.<other>.adapters.*`, `api.<other>.entrypoints.*`,
`api.<other>.domain.models`, `api.<other>.domain.enums`,
`api.<other>.domain.events._private`) is forbidden by
`import-linter`. If you need a sibling's data, add a `service_layer.queries`
handler in the owning module, or read a value off the returned aggregate (a
domain property) — don't import its internals.

**Carve-out policy:** a new cross-module import not on the façade needs an entry
in `pyproject.toml`'s `ignore_imports` *with a comment explaining why*, a real
importer, and reviewer sign-off. Prefer a `service_layer.queries` handler.

### Layer rules

Detailed, per-layer rules live in `.claude/rules/`:
`domain-purity.md`, `adapters.md`, `service-layer.md`, `entrypoints.md`, and
`tests.md` for tests. Read the relevant one before editing a layer.

### Key patterns

- **Depth-counted UnitOfWork** (`shared/infrastructure/unit_of_work.py`):
  `async with unit_of_work:` is reentrant; only the outermost block commits, so
  a handler can compose other handlers under one transaction. The UoW holds
  every module's repositories (`unit_of_work.<module>_<entities>`) on one
  session. It is the Postgres transaction boundary.
- **Domain models** are framework-free dataclasses in `domain/models.py`,
  mapped imperatively in `adapters/orm.py` via
  `mapper_registry.map_imperatively(...)`. Mapped entities are mutable and not
  slotted (SQLAlchemy hydrates in place); commands/events are frozen + slotted.
- **Errors:** service handlers raise `DomainError` subclasses; `create_app()`
  translates each base class to its HTTP status. Module subclasses inherit
  dispatch.
- **Events:** handlers append to `unit_of_work.collected_events`, and the
  commit hands them to the unit of work's publishers
  (`api.entrypoints.unit_of_work.EVENT_PUBLISHERS`) in the same transaction;
  with none (a project without eventing) nothing subscribes, and the commit
  drops them. A module's events live in `domain/events/`: `public.py` (handled by another
  module, a versioned contract) and `_private.py` (its own). Tests assert on
  `FakeUnitOfWork.published_events`.
<!-- [eventing-only] -->
- **Event handlers** (`docs/eventing.md`, read it before adding an event or a
  handler): eventing's publisher writes the events to the outbox, and eventing
  relays and delivers them at least once. Subscribe in `entrypoints/event_handlers.py` with
  `events = EventHandlers(consumer="<module>")` and `@events.handle(Event)`:
  inline `(event, unit_of_work)` for Postgres-only work, or
  `deferred=True, runs=<command handler>` with a pure `event -> command | None`
  for anything else. Every handler must be safe to run twice and late.
<!-- [/eventing-only] -->
- **Routers** are thin: parse → build `Command` / query params → call the
  handler with the injected UoW → serialise via `schemas.py`. No business logic,
  no `HTTPException`, no SQLAlchemy.
- **Schemas** inherit `BaseSchema` (camelCase on the wire). Reuse
  `PaginationParams` / `PaginationMeta`.

<!-- [web-only] -->
## Frontend

`web/` mirrors the backend: `web/src/features/<module>/` per module, reached
only through its `index.ts` façade; `types.ts` is its pure domain, and its wire
types are generated from the API's OpenAPI (`just api-types`), never written by
hand. `docs/frontend.md` is the whole design (layout, contracts, route states,
forms, Untitled UI, tests): read it before working in `web/`. Per-file rules
load from `.claude/rules/web-*.md`.
<!-- [/web-only] -->

## Adding a new module

Generate it; build modules by hand only when the generator can't express them.

```
just new-module <module> <entity> [--plural <entities>]   # e.g. bookings reservation
just create-migration "add <module>" && just apply-migration
```

It writes a working module: one aggregate (`name`, `description`), CRUD over
`/<entities>`, a private `<Entity>Created` event and tests at every layer
(plus, with eventing, an empty `entrypoints/event_handlers.py`, and with
`web/`, its feature and list/detail pages). It connects it everywhere a module
is listed (`register_all_orm_mappings()`, the unit of work, `create_app()`,
`EVENT_HANDLERS` with eventing, root settings, the `import-linter`
contracts, `tests/fakes.py`, `tests/factory.py`, and the web navigation, MSW
defaults, API types and route tree). From there,
shape the aggregate: fields, invariants as domain methods, events.

The connection points are `[new-module:<slot>]` comments in those files; keep
them. A new place that must list every module gets a marker there and an entry
in `src/scaffold/edits.py`; `just scaffold-check` proves a generated module
still passes `just check`.

## Tests

Module-first: everything scoped to one module lives under `tests/<module>/`,
mirroring the source layers (`domain/`, `adapters/`, `service_layer/`, `rest/`).
Cross-module/system flows go in `tests/integration/`. Architecture invariants
live in `tests/architecture/`.

- Service-layer and REST tests are written in **steps**, not docstrings: a test
  takes `given`, `when` and `then` and reads as its specification
  (`given.a_reservation(...)`, `await when.the_reservation_is_cancelled(...)`,
  `then.the_reservation(...).is_cancelled()`). The base is `tests/steps.py`: one
  `Scenario` per test (the `scenario` fixture: the fake UoW, the last result or
  `DomainError`, the REST client). `when` keeps a `DomainError` for
  `then.it_fails_with(...)`, and one nobody checks fails the test. A module's
  vocabulary is `tests/<module>/steps.py`, its fixtures
  `tests/<module>/conftest.py`, and `rest/conftest.py` swaps `when` for
  requests. `.claude/rules/tests.md` has the rules; read it before writing a test.
- Group tests in classes by scenario, named for what holds
  (`test_an_unknown_one_is_not_found`). No GIVEN-WHEN-THEN docstrings; a
  docstring only says what the name can't.
- Domain, adapter, architecture and machinery tests (the envelope, the unit of
  work, the generator) stay plain arrange-act-assert: one call, nothing for
  the steps to keep.
- Use `tests/factory.py` to build domain objects; `tests/fakes.py` for the
  in-memory UoW + repositories (service-layer and router tests need no DB).
- Adapter tests run against in-memory SQLite (`db_session` fixture) — no Docker;
  `session_factory` gives a real `SqlAlchemyUnitOfWork` the same database.
- Cross-module flows with no module to borrow (the envelope's and eventing's
  tests, the integration tests) use test-local stand-ins: `tests/events.py`
  declares a `billing` module's events.
- Override dependencies via `app.dependency_overrides[dependency] = lambda: fake`
  — never patch internals. `serve()` (`tests/steps.py`) does it for router
  tests: `get_unit_of_work` and `get_current_user` from the scenario, the rest
  through `overrides=`.
- Run `just lint-imports` / `just arch-test` after changes that touch module
  boundaries.
