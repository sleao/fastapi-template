# Eventing

Events between modules, and work that runs after a commit. The design follows
the eventing of a production modular monolith this one came out of. It
drops the cloud-specific parts and puts the transport behind a port.

It is optional: a project made with `include_eventing=false` has none of this,
and its commits drop their events; `copier update --trust --data
include_eventing=true` brings it in (README, "Adding eventing later").

```
service handler ──append──▶ unit_of_work.collected_events
        │
UoW._commit ──EVENT_PUBLISHERS── record_in_outbox: INSERT eventing_outbox,
        │                        same transaction as the change
        │
relay (procrastinate periodic task, every 2 s)
        │   claims rows FOR UPDATE SKIP LOCKED, one delivery per consumer,
        │   deletes the rows once the transport took them
        ▼
EventTransport.publish ──▶ procrastinate job `eventing.deliver` (queue `eventing`)
        │
worker ──▶ deliver_event(delivery, attempt, subscriptions, unit_of_work)
        ├─ inline:   handler(event, uow) + eventing_processed row, one transaction
        ├─ deferred: handler(event) -> command | None, `runs(command, uow)`, then processed
        └─ failure:  eventing_failures (retrying → dead), raise for a retry, until the last
```

## Why an outbox

An in-process bus that delivers after the commit loses the event when the
process dies between the commit and the delivery. It also drops the rest of the
queue when one handler fails. The outbox makes the event part of the change:
it exists exactly when the change does. Everything after the commit is at least
once, and each handler is written to be safe under that.

## Writing an event

- Each module keeps its events in `domain/events/`:
  - `public.py`: events another module handles. They are versioned contracts,
    and the façade lets other modules import only this file.
  - `_private.py`: events only the module itself may handle. They change freely.
- An event starts private. It moves to `public.py` in the change that adds its
  first handler in another module. `tests/architecture/test_event_handlers.py` fails on
  a public event that no other module handles. `Subscription` refuses a handler
  for another module's private event as soon as it is declared.
- Name it as a fact (`InvoiceSettled`), never as an instruction to one
  consumer. Set `name` (unique, `"<module>.<snake_case>"`, and never renamed
  once handled) and `schema_version`. `source` comes from the module.
- An event carries no actor. Its `correlation_id` (from the request's
  `X-Correlation-ID`) and `causation_id` (the event whose handling recorded it)
  lead back to the request.
- Compatible change: add an optional field and keep `schema_version`, since a
  handler ignores fields it doesn't declare. Breaking change, or a change of
  meaning: a new event with a new name, published beside the old one for a
  release. A handler accepts its event's current and previous `schema_version`.
  It retries a newer one (the producer is a release ahead) and dead-letters
  anything older at once.

## Handling an event

In the consuming module's `entrypoints/event_handlers.py`, say a `shipping`
module reacting to a `billing` module's public `InvoiceSettled`:

```python
events = EventHandlers(consumer="shipping")

@events.handle(InvoiceSettled)                      # inline
async def release_shipment(event, unit_of_work): ...

@events.handle(InvoiceSettled, deferred=True, runs=notify_carrier)
def book_pickup(event) -> NotifyCarrier | None:     # deferred: pure, sync
    return NotifyCarrier(invoice_id=event.invoice_id)
```

`tests/integration/test_event_delivery.py` runs this path end to end over
procrastinate's in-memory queue.

- **Inline:** Postgres work only, through the unit of work it is given. Its
  work and the `eventing_processed` row commit together, so its effect happens
  once.
- **Deferred:** anything outside Postgres (HTTP, email, files), or too slow for
  one transaction. The pure function is easy to test, and `runs` is an ordinary
  service-layer command handler. The command's work commits apart from the
  processed record, so **its handler must be safe to run twice**.
- Add the module's `events` to `api.entrypoints.eventing.EVENT_HANDLERS`. The
  architecture test fails while it is missing.

## Rules every handler holds

Delivery is at least once and in no order. Neither procrastinate nor any other
transport can make an effect happen once and in order; the handler does.

1. **A second run changes nothing.** Read current state and stop where the work
   is already done, or claim the work under a unique key. Inline handlers get
   this from `eventing_processed`.
2. **An older fact never overwrites a newer one.** A handler that stores state
   from an event applies it only when the event's aggregate version is newer
   than the one it applied, and keeps that version beside the state.
3. **Fail by raising.** The retry (exponential, `EVENTING_MAX_RETRIES`) and the
   record of the failure belong to eventing. Raise `PermanentError`
   (`api.shared.domain.errors`) for a failure no retry would fix, and it is
   dead at once.
4. **Say where a new handler starts.** It sees only events published after it
   is deployed. If it needs the past, backfill from current state.

Test each one in the service layer: call the handler twice, and apply the newer
fact before the older.

## Picking the mechanism

The first row that fits wins.

| Need | Mechanism |
| --- | --- |
| The caller needs the result in its response | A query or command through the other module's façade. An event never answers. |
| It must succeed or fail with the change | The command, called inline under the same `async with unit_of_work:`. Across modules, question the boundary first. |
| Same module, after the commit, outside Postgres or slow | A private event and a deferred handler of the module's own. |
| Another module must know | A public event. Its handler is inline if Postgres-only, otherwise deferred. |
| Time passing makes work due | A procrastinate periodic task that finds what is due and defers one task per item. |

## Failures and dead letters

`eventing_failures` keeps one row per (event, consumer). Its status moves
through `retrying` → `dead` (out of attempts, or permanent) → `redelivering` /
`discarded`, or to `recovered` once a retry succeeds. Staff use
`/eventing/failures`:

- `GET ?status=dead` lists them.
- `POST /{id}/redeliver` sends the message again **to that consumer only**. A
  failed redelivery is dead at once, so staff learn right away whether their
  fix worked.
- `POST /{id}/discard` with a `reason` settles it without handling, and marks
  it processed so that a late delivery counts as a duplicate.

The routes take the authenticated user. Restrict them to staff once the auth
seam knows roles.

## Running it

- `just tasks-schema` creates procrastinate's tables once per database. Alembic
  ignores them (`migrations/env.py`); eventing's own three tables come through
  `just create-migration`.
- `EVENTING_WORKER=in_process` (the default): the API's lifespan runs the
  worker. That means one container and nothing else to deploy.
- `EVENTING_WORKER=off` plus `just worker`: the worker runs as its own process,
  so handlers stay off the API's CPU and the two can scale apart.
- Latency from commit to handler is up to the relay period (2 s).

## Swapping the transport

`EventTransport.publish(deliveries)` (`api.eventing.adapters.transport`) is the
port out, and `deliver_event` (`api.eventing.service_layer.delivery`) is the
way in. To move to Pub/Sub, for instance:

1. Write a `PubSubTransport(EventTransport)` that publishes each delivery, for
   example to one topic per event with one subscription per consumer.
2. Add an entrypoint, such as a push route, that decodes the message, builds
   `Attempt` from the transport's delivery count, and calls `deliver_event`.
3. Bind it in `api.entrypoints.runtime` and run the relay from a scheduler.

The unit of work's side is a seam too: the commit hands its events to
`EVENT_PUBLISHERS` (`api.entrypoints.unit_of_work`), and `record_in_outbox` is
the only one. Another publisher goes beside it there, in the same transaction.

No module changes: modules only append events and declare `@events.handle`.
Contract 5 in `pyproject.toml` keeps procrastinate out of the business modules.
