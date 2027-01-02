# Repository map

> One-screen orientation for new engineers and AI agents. For the full
> rationale see `docs/architecture.md`; for layer rules see `.claude/rules/`.

## Modules

| Module | Purpose | Router | Public façade |
| --- | --- | --- | --- |
| `<module>` | A business capability (`just new-module`) | `src/api/<module>/entrypoints/api.py` | `service_layer.{queries,commands}`, `domain.{events.public,commands,errors}` |

Each module is a `domain → adapters → service_layer → entrypoints` stack.

<!-- [eventing-only] -->
## Eventing

| Path | Purpose |
| --- | --- |
| `src/api/eventing/` | Outbox, relay, delivery to each consumer, failures and dead letters (`/eventing/failures`); no façade, modules use `shared.infrastructure.subscriptions` |
| `src/api/eventing/service_layer/outbox.py` | `record_in_outbox`: the event publisher the unit of work commits through |
| `src/api/shared/infrastructure/subscriptions.py` / `tasks.py` | `EventHandlers` / the procrastinate app |
| `src/api/entrypoints/eventing.py` | `EVENT_HANDLERS`: every module's event handlers |
| `src/api/entrypoints/runtime.py` / `worker.py` | Eventing bound, the task queue and the in-process worker / the worker on its own |
| `docs/eventing.md` | Events, handlers, the rules they hold, dead letters, swapping the transport |
<!-- [/eventing-only] -->

## Cross-cutting

| Path | Purpose |
| --- | --- |
| `src/api/shared/domain/` | Pure-Python kernel: `errors`, `events` (the envelope), `request_context`, `identifiers`, `time`, `patches` |
| `src/api/shared/infrastructure/` | `database` (registry + mixins), `session`, `unit_of_work` (and the `EventPublisher` seam), `repository`, `dependencies`, `auth` |
| `src/api/shared/entrypoints/schemas.py` | `BaseSchema`, `PaginationParams`, `PaginationMeta`, `UserIdentity` |
| `src/api/entrypoints/main.py` | `create_app()` — composition root |
| `src/api/entrypoints/lifespan.py` | What the API holds open: the database, the unit of work factory |
| `src/api/entrypoints/unit_of_work.py` | `EVENT_PUBLISHERS` and the unit of work every request and task opens |
| `src/api/entrypoints/_error_handlers.py` | `DomainError → HTTP` translators |
| `migrations/env.py` | Alembic env — calls `register_all_orm_mappings()` |
| `src/api/entrypoints/openapi.py` | Prints the frontend's OpenAPI document (no operator routes); `just api-types` turns it into its types |

## Scaffolding

| Path | Purpose |
| --- | --- |
| `src/scaffold/` | `just new-module`: names, template rendering, wiring at `[new-module:<slot>]` markers |
| `src/scaffold/templates/` | The generated module's files (`[[token]]` placeholders) |
| `src/scaffold/edits.py` | Every place a module gets listed, as data |

<!-- [template-only] -->
## Template

| Path | Purpose |
| --- | --- |
| `copier.yml` | The questions and the tasks Copier runs (`scaffold.project`, a first module) |
| `src/scaffold/project.py` | Gives a fresh copy the project's identity; deleted from the project after |
| `{{ _copier_conf.answers_file }}.jinja` | Becomes a project's `.copier-answers.yml`, for `copier update` |
| `.github/workflows/template.yml` | `just scaffold-check` and `just template-check`; template only |
<!-- [/template-only] -->

<!-- [web-only] -->
## Frontend (`web/`, see `docs/frontend.md`)

| Path | Purpose |
| --- | --- |
| `web/src/features/<module>/` | One per backend module; `index.ts` is its façade, `types.ts` its pure domain |
| `web/src/routes/` | TanStack Router file routes (pages) |
| `web/src/app/` | Router, providers, app shell |
| `web/src/shared/api/` | Typed client, `ApiError`, query client, generated `schema.gen.ts` |
| `web/src/shared/components/` | The app's composites; `ui/` is vendored Untitled UI (never edited) |
| `web/.dependency-cruiser.cjs` | The frontend's import contracts |
<!-- [/web-only] -->

## Tooling

| Command | What it does |
| --- | --- |
| `just dev-api` | Run the API via `uvicorn --factory api.entrypoints.main:create_app` |
| `just lint-imports` | Run the import-linter contracts |
| `just arch-test` | Run `tests/architecture/` |
| `just test` | Full pytest suite |
| `just check` | Every gate, as CI (`.github/workflows/ci.yml`) runs it |
| `just db` / `just apply-migration` | Postgres + migrations |

<!-- [eventing-only] -->
| Eventing command | What it does |
| --- | --- |
| `just worker` / `just tasks-schema` | The task worker on its own / procrastinate's tables |
<!-- [/eventing-only] -->

## Tests

| Path | Purpose |
| --- | --- |
| `tests/steps.py` | `Scenario`, the `Given`/`When`/`Then` bases and `serve()`: tests as steps |
| `tests/conftest.py` | `scenario` (fails a test that leaves a domain error unchecked), `session_factory`, `db_session` |
| `tests/<module>/steps.py` | A module's vocabulary; its `conftest.py` makes `given`, `when`, `then` |
| `tests/fakes.py` / `tests/factory.py` | The in-memory unit of work and repositories / domain objects with defaults |
| `tests/events.py` | Events for tests outside any module, and a `billing` module's stand-ins |

## Architecture tests (`tests/architecture/`)

- `test_lint_imports_runs.py` — the import-linter contracts pass.
- `test_no_orm_in_domain.py` — no ORM/framework tokens in any `domain/`.
- `test_uow_wires_modules.py` — the UoW exposes every module's repos.
- `test_events.py` — `events/{public,_private}` split, unique names.
<!-- [eventing-only] -->
- `test_event_handlers.py` — every module's handlers gathered, public events have a foreign handler.
<!-- [/eventing-only] -->
- `test_module_layout.py` — a module holds only its layers.
- `test_routers_mounted.py` — every module's known routes are live.
- `test_module_settings_env_prefix.py` — each module's settings uses its `<MODULE>_` prefix.
