# Repository map

> One-screen orientation for new engineers and AI agents. For the full
> rationale see `docs/architecture.md`; for layer rules see `.claude/rules/`.

## Modules

| Module | Purpose | Router | Public façade |
| --- | --- | --- | --- |
| `catalog` | Products (CRUD + discontinue) | `src/api/catalog/entrypoints/api.py` | `service_layer.{queries,commands}`, `domain.{events.public,commands,errors}` |
| `ordering` | Orders; reads catalog via façade; reacts to `ProductDiscontinued` | `src/api/ordering/entrypoints/api.py` | `service_layer.{queries,commands}`, `domain.{events.public,commands,errors}` |
| `eventing` | Outbox, relay, delivery to each consumer, failures and dead letters | `src/api/eventing/entrypoints/api.py` | none: modules use `shared.infrastructure.subscriptions` |

Each module is a `domain → adapters → service_layer → entrypoints` stack.

## Cross-cutting

| Path | Purpose |
| --- | --- |
| `src/api/shared/domain/` | Pure-Python kernel: `errors`, `events` (the envelope), `request_context`, `identifiers`, `time`, `patches` |
| `src/api/shared/infrastructure/` | `database` (registry + mixins), `session`, `unit_of_work`, `subscriptions` (`EventHandlers`), `tasks` (procrastinate app), `repository`, `dependencies`, `auth` |
| `src/api/shared/entrypoints/schemas.py` | `BaseSchema`, `PaginationParams`, `PaginationMeta`, `UserIdentity` |
| `src/api/entrypoints/main.py` | `create_app()` — composition root |
| `src/api/entrypoints/lifespan.py` / `worker.py` | DB + task queue + in-process worker / the worker on its own |
| `src/api/entrypoints/eventing.py` | `EVENT_HANDLERS`: every module's event handlers |
| `docs/eventing.md` | Events, handlers, the rules they hold, dead letters, swapping the transport |
| `src/api/entrypoints/_error_handlers.py` | `DomainError → HTTP` translators |
| `migrations/env.py` | Alembic env — calls `register_all_orm_mappings()` |
| `src/api/entrypoints/openapi.py` | Prints the OpenAPI document; `just api-types` turns it into the frontend's types |

## Scaffolding

| Path | Purpose |
| --- | --- |
| `src/scaffold/` | `just new-module`: names, template rendering, wiring at `[new-module:<slot>]` markers |
| `src/scaffold/templates/{backend,web}/` | The generated module's files (`[[token]]` placeholders) |
| `src/scaffold/edits.py` | Every place a module gets listed, as data |

## Frontend (`web/`, see `docs/frontend.md`)

| Path | Purpose |
| --- | --- |
| `web/src/features/<module>/` | One per backend module; `index.ts` is its façade, `types.ts` its pure domain |
| `web/src/routes/` | TanStack Router file routes (pages) |
| `web/src/app/` | Router, providers, app shell |
| `web/src/shared/api/` | Typed client, `ApiError`, query client, generated `schema.gen.ts` |
| `web/src/shared/components/` | The app's composites; `ui/` is vendored Untitled UI (never edited) |
| `web/.dependency-cruiser.cjs` | The frontend's import contracts |

## Tooling

| Command | What it does |
| --- | --- |
| `just dev-api` | Run the API via `uvicorn --factory api.entrypoints.main:create_app` |
| `just lint-imports` | Run the 5 import-linter contracts |
| `just worker` / `just tasks-schema` | The task worker on its own / procrastinate's tables |
| `just arch-test` | Run `tests/architecture/` |
| `just test` | Full pytest suite |
| `just db` / `just apply-migration` | Postgres + migrations |

## Architecture tests (`tests/architecture/`)

- `test_lint_imports_runs.py` — the import-linter contracts pass.
- `test_no_orm_in_domain.py` — no ORM/framework tokens in any `domain/`.
- `test_uow_wires_modules.py` — the UoW exposes every module's repos.
- `test_events.py` — `events/{public,_private}` split, public events have a foreign handler, unique names, every module's handlers gathered.
- `test_routers_mounted.py` — every module's known routes are live.
- `test_module_settings_env_prefix.py` — each module's settings uses its `<MODULE>_` prefix.
