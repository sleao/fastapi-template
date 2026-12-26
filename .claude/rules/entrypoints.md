# Entrypoints — the only place HTTP exists

Applies to `src/api/<module>/entrypoints/**`.

- `api.py` defines a single FastAPI `APIRouter`. Routes are thin: parse input →
  build a domain `Command` (writes) or query params (reads) → call
  `service_layer.{commands,queries}.<handler>(command, unit_of_work)` →
  serialise the result via the module's `schemas.py`.
- No business logic. No `HTTPException` for domain conditions — those are
  `DomainError` subclasses raised by the service layer and translated centrally.
- No SQLAlchemy session reach-around. Inject `UnitOfWorkDep` (from
  `api.shared.infrastructure.dependencies`) and pass it to the handler.
- `schemas.py` request/response models inherit `BaseSchema` (camelCase on the
  wire). Reuse `PaginationParams` / `PaginationMeta` from
  `api.shared.entrypoints.schemas` — inject `PaginationParams` via `Depends()`.
- `dependencies.py` holds module-scoped `Depends` factories (e.g. an ABAC
  resource loader).
<!-- [eventing-only] -->
- `event_handlers.py` holds `events = EventHandlers(consumer="<module>")` and
  this module's `@events.handle(Event)` subscriptions, gathered by
  `api/entrypoints/eventing.py`. Inline: `async (event, unit_of_work)`,
  Postgres only. Deferred: `deferred=True, runs=<command handler>` on a pure,
  sync `event -> command | None`. Another module's events only from its
  `domain.events.public`. See `docs/eventing.md`.
<!-- [/eventing-only] -->
- `settings.py` is a `BaseSettings` with this module's `<MODULE>_` env prefix.
