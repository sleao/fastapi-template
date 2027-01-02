# FastAPI Domain Template

<!-- [template-only] -->
A [Copier](https://copier.readthedocs.io) template for modular-monolith
FastAPI services. Everything below this section describes what a project made
from it gets; the repository itself is such a project, with no business module
yet, and passes every gate as one.

## Create a project

Needs `uv` (for `uvx`), `just`, and, for `web/`, Node 22+ and `pnpm`.

```bash
uvx copier copy --trust gh:sleao/fastapi-template my-app
```

It asks for the name, a one-line description, whether to include `web/` and
eventing (the outbox, delivery of events to other modules' handlers, the
procrastinate task queue and its worker), and an optional first module and
entity (`bookings` / `reservation`), which it generates with `just
new-module`. `--defaults` takes every default: named after the folder, with
`web/` and eventing, no module. `--trust` lets it run
`src/scaffold/project.py`, which gives the copy the project's name.

Then, in the new project, commit before anything else, so `copier update` has
a starting point:

```bash
git init && git add -A && git commit -m "Start from fastapi-template"
```

## Working on the template

`just check` and `just scaffold-check` work here as in any project.
`just template-check` creates three projects and runs every gate in each,
before and after one more `just new-module`: one with `web/`, eventing and a
first module; one with neither `web/` nor eventing; and one with `web/` and no
eventing that then adds it with `copier update` and must still pass. Copier
renders the committed template, so commit first. `.github/workflows/template.yml` runs both checks; projects
don't get that file. Tag a release so projects update to a known version.
<!-- [/template-only] -->

A modular monolith in the **cosmic-python** style (Ports & Adapters + service
layer + domain events). Each business capability is a self-contained
module — `domain → adapters → service_layer → entrypoints` — and modules talk
to each other only through a narrow public façade. The boundaries are
**enforced by tooling** (`import-linter` + `tests/architecture/`), so the
architecture can't silently rot.

<!-- [web-only] -->
The React frontend in `web/` follows the same shape: one feature per backend
module, reached only through its `index.ts` façade, with types generated from
the API's OpenAPI and the boundaries checked by `dependency-cruiser`.
<!-- [/web-only] -->

Business modules are generated, not written from scratch:
`just new-module <module> <entity>` writes one with CRUD, an event and tests at
every layer, and connects it everywhere a module is listed.

## Stack

Python 3.14+ · FastAPI · SQLAlchemy 2.0 (async) · Pydantic v2 · Postgres ·
Alembic · `uv` · `just` · `ruff` · `pytest` · `import-linter`.

<!-- [eventing-only] -->
Eventing: procrastinate, a task queue over the same Postgres.
<!-- [/eventing-only] -->

<!-- [web-only] -->
Frontend: React 19 · TypeScript · Vite · TanStack Router / Query / Form · Zod ·
Tailwind v4 · Untitled UI (open-source) · Vitest + MSW · `openapi-typescript` ·
`dependency-cruiser` · `pnpm`.
<!-- [/web-only] -->

## Quickstart

```bash
cp .env.tpl .env          # adjust if needed
uv sync                   # install deps (incl. dev group)
just new-module bookings reservation   # your first module
just db                   # start Postgres 17 (Docker)
just create-migration "initial schema"   # autogenerate from the ORM
just apply-migration
just dev-api              # http://localhost:8000/api/v1/docs
```

<!-- [eventing-only] -->
Eventing's task queue needs its tables once per database, before `just
dev-api` (which runs the task worker too):

```bash
just tasks-schema         # procrastinate's task-queue tables
```
<!-- [/eventing-only] -->

<!-- [web-only] -->
```bash
just install-web          # frontend deps (pnpm)
just dev-web              # http://localhost:5173 (proxies /api to the API)
```
<!-- [/web-only] -->

Run the gates anytime (no Docker needed — tests use in-memory SQLite + fakes):

```bash
just test          # full suite
just arch-test     # architecture invariants only
just lint          # ruff check + format check
just lint-imports  # the import-linter contracts
just check         # every gate: what CI (.github/workflows/ci.yml) runs
```

## Layout

```
src/api/
├── shared/                 # cross-cutting kernel (not a business module)
│   ├── domain/             # pure-Python: errors, events, identifiers, time, patches
│   ├── infrastructure/     # database, session, unit_of_work, repository, dependencies, auth
# [eventing-only]
│   │                       #   + subscriptions (EventHandlers), tasks (procrastinate app)
# [/eventing-only]
│   └── entrypoints/schemas.py   # BaseSchema, PaginationParams/Meta, UserIdentity
├── <module>/               # each business module (just new-module):
│   ├── domain/             #   models, commands, events/{public,_private}, errors
│   ├── adapters/           #   orm.py (imperative mapping) + repositories.py
│   ├── service_layer/      #   commands.py (writes) + queries.py (reads)
│   ├── entrypoints/        #   api.py (router), schemas.py, event_handlers.py (with eventing)
│   └── settings.py         #   <MODULE>_ env prefix
# [eventing-only]
├── eventing/               # outbox, relay, delivery, failures (/eventing/failures)
# [/eventing-only]
└── entrypoints/
    ├── main.py             # create_app() — composition root
    ├── lifespan.py         # what the API holds open: the database, the unit of work factory
    ├── unit_of_work.py     # the unit of work, and where its commits' events go
# [eventing-only]
    ├── runtime.py          # eventing bound, the task queue, the in-process worker
    ├── worker.py           # the worker on its own (`just worker`)
    ├── eventing.py         # every module's event handlers
# [/eventing-only]
    ├── _error_handlers.py  # DomainError → HTTP
    └── settings.py
src/scaffold/ # the module generator (just new-module)
tests/        # module-first: tests/<module>/{steps.py,domain,adapters,service_layer,rest}/ + integration/ + architecture/
migrations/   # Alembic (env.py calls register_all_orm_mappings)
docs/         # architecture.md (the design), eventing.md with eventing (events, handlers, failures)
.claude/rules/              # per-layer rules for agents and humans
```

<!-- [web-only] -->
`web/` is the React frontend: `web/src/features/<module>/` mirrors
`src/api/<module>/` (`docs/frontend.md`).
<!-- [/web-only] -->

## How a request flows

```
HTTP → entrypoints/api.py     parse → build Command / query params
     → service_layer          open UoW, orchestrate, raise DomainError, collect events
     → adapters/repositories  SQLAlchemy ↔ domain entities
     → domain                 invariants & behaviour (pure Python)
   ← entrypoints/schemas.py    serialise (camelCase) ; DomainError → HTTP centrally
```

Across modules, a command calls another module's façade handler under the
same depth-counted unit of work, so both changes commit or roll back together.
<!-- [eventing-only] -->
An event a module records reaches the other modules' handlers after the
commit, at least once (`docs/eventing.md`).
<!-- [/eventing-only] -->

## Make it yours

1. Generate your modules: `just new-module <module> <entity>`, then shape the
   aggregate (see **"Adding a new module"** in `CLAUDE.md`).
2. Wire real authentication in `shared/infrastructure/auth.py` (the shipped stub
   is dev-only and trusts any token).
   <!-- [web-only] -->
   Its frontend half is `web/src/shared/auth/auth.ts`.
   <!-- [/web-only] -->
3. Tighten `ALLOWED_ORIGINS` in `entrypoints/main.py`.
4. Keep `just check` green — it is your guardrail.

## Updating from the template

`.copier-answers.yml` records the template version and your answers.
`uvx copier update --trust` brings in what changed in the template since, as a
merge with your changes (conflicts are left inline to resolve); commit first.

### Adding eventing later

A project made without eventing still records events: each command appends
them to `unit_of_work.collected_events`, and the commit hands them to no
publisher, so they are dropped. To deliver them to other modules' handlers:

```bash
uvx copier update --trust --data include_eventing=true
uv sync                                   # procrastinate is back in uv.lock
just create-migration "add eventing" && just apply-migration   # eventing's three tables
just tasks-schema                         # procrastinate's own tables, once per database
just check
```

The update brings the eventing module, the outbox publisher, the task queue,
the worker and their tests; modules you already have need no change. Two
things it can't do for them, both only when you want them:

- A module made before has no `entrypoints/event_handlers.py`. To subscribe
  it to an event, write one as `docs/eventing.md` shows and add its `events`
  to `EVENT_HANDLERS` in `api/entrypoints/eventing.py`. Modules generated from
  then on get both.
- Events dropped before the update are gone: a handler sees only events
  committed after eventing is deployed.

## Learn more

- `docs/architecture.md` — the design: layers, façade, UoW, events, the
  contracts.
<!-- [web-only] -->
- `docs/frontend.md` — the frontend: features and façades, the contracts,
  generated API types, route states, forms, Untitled UI, tests.
<!-- [/web-only] -->
<!-- [eventing-only] -->
- `docs/eventing.md` — the outbox, inline and deferred handlers, the rules every
  handler holds, dead letters, and how to swap procrastinate for another
  transport.
<!-- [/eventing-only] -->
- `CLAUDE.md` — agent/contributor rules + adding a module (`just new-module`).
- `.claude/rules/` — focused rules per layer.
- `INDEX.md` — one-screen repository map.
