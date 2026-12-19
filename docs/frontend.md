# Frontend (`web/`)

The frontend is a Vite SPA laid out like the backend: one **feature** per
backend module, talking to the others only through a **façade**, with the
boundaries checked by tooling (`dependency-cruiser`, the web counterpart of
`import-linter`). Read this before adding a feature, a route or a contract.

Stack: React 19, TypeScript, Vite, TanStack Router (file-based routes),
TanStack Query (server state), TanStack Form + Zod (forms), Tailwind v4,
Untitled UI on react-aria-components, Vitest + Testing Library + MSW,
`openapi-typescript` + `openapi-fetch` for the API types and client.

## Layout

```
web/src/
├── main.tsx                 # mounts providers + router
├── app/                     # composition root: router, providers, app shell, navigation
├── routes/                  # TanStack Router file routes (pages): compose features
├── features/<module>/       # one per backend module (just new-module)
│   ├── index.ts             #   the façade: the only file others import
│   ├── types.ts             #   domain types, pure TypeScript
│   ├── <entity>.dto.ts      #   wire types, re-exported from schema.gen.ts
│   ├── <entity>.mapper.ts   #   dto ↔ domain, pure functions
│   ├── <entity>.schema.ts   #   form schema (Zod) and form ↔ domain conversions
│   ├── <entity>.queries.ts  #   TanStack Query hooks: the only code that calls the API
│   └── components/          #   UI, in domain types
├── shared/
│   ├── api/                 # client, ApiError, query client, pagination, schema.gen.ts
│   ├── auth/                # the auth seam (pairs with api/shared/infrastructure/auth.py)
│   ├── form/                # useAppForm and its field components
│   ├── components/          # the app's composites; ui/ = vendored Untitled UI
│   ├── config/ utils/
└── test/                    # setup, MSW server + handlers, fixtures, render helpers
```

## Backend ↔ frontend, layer by layer

| Backend (`src/api/<module>/`) | Frontend (`web/src/features/<module>/`) |
| --- | --- |
| `service_layer.queries` / `commands` + `domain.events.public` (the façade) | `index.ts` |
| `domain/` (pure Python) | `types.ts` (pure TypeScript) |
| `entrypoints/schemas.py` (the wire) | `<entity>.dto.ts`, generated from it |
| `adapters/` (talks to the outside) | `<entity>.queries.ts` + `<entity>.mapper.ts` |
| `entrypoints/api.py` (thin routes) | `routes/` (thin pages: fetch, compose, render a state) |
| `import-linter` contracts | `web/.dependency-cruiser.cjs` |

## The contracts

`just lint-web` runs them; each rule in `web/.dependency-cruiser.cjs` carries
its reason. In short:

- A feature imports another feature, and a route imports a feature, only
  through its `index.ts`.
- `shared/` and `app/` import no feature; nothing imports a route.
- `types.ts` imports nothing but its own feature's `types.ts`; a mapper imports
  no React, TanStack or API client.
- Only `*.queries.ts` imports `shared/api/client.ts`.
- Only dto, mapper and queries files see the wire types (`*.dto.ts`,
  `schema.gen.ts`); everything else speaks the feature's domain types, so an
  API rename touches one mapper.
- `shared/components/ui/` depends on nothing of the app.

A new cross-feature need goes in the owning feature's `index.ts`, the same
answer as a `service_layer.queries` handler on the backend.

## API types

`web/src/shared/api/schema.gen.ts` is generated from the API's own OpenAPI
document (`python -m api.entrypoints.openapi`). After changing a route or a
Pydantic schema, run `just api-types` and commit the result; `just
api-types-check` (part of `just check`) fails when it is stale. A renamed field
then fails `tsc` in the mapper, the one place that reads the wire shape.

`dto.ts` files only re-export from it (`components["schemas"]["InvoiceResponse"]`).
Every mapper maps an enum through an exhaustive `Record<DtoEnum, DomainEnum>`, so
a value the backend adds fails `tsc` until it is mapped.

## Server state

- Each entity's hooks live in `<entity>.queries.ts`: a key factory
  (`invoiceKeys`), `queryOptions` builders (shared by hooks and route loaders),
  `use<Entity>` hooks and mutations.
- A query function calls `unwrap(await apiClient.GET(...))`, which returns the
  data or throws an `ApiError` (`status`, `detail`, `code`), and maps the result
  to domain types.
- `staleTime` follows the data: static lookup 1 h, list 5 min, one record 30 s,
  frequently updating about 60 s.
- A mutation's `onSuccess` writes the saved record into its detail key and
  invalidates the lists.
- Retries: only what can recover (no response, 5xx, 408, 429), twice
  (`shared/api/query-client.ts`).

## Route states

A route loader only prefetches (`queryClient.prefetchQuery`); the component
reads the same query and renders exactly one state, from
`shared/components/route-state.tsx`:

| The route is… | Render |
| --- | --- |
| waiting on data | `RouteLoadingState` (label required) |
| pointed at an id that is not one (`isNotFoundError`) | `RouteNotFoundState`, with a link back |
| unable to load (anything else) | `LoadErrorState`, with a retry |
| genuinely empty, or nothing matches the filter | `EmptyListState` |

A failed mutation shows its error where the user acted, through `ErrorMessage`.
List filters and paging live in the URL (`validateSearch` with Zod).

## Forms

Build every form with `useAppForm` (`shared/form/form.ts`): one Zod schema,
passed as both the `onBlur` and `onSubmit` validator. Form values are strings,
as inputs hold them; the feature's `<entity>.schema.ts` converts them to the
domain (`toInvoiceDraft`) and back. After a successful save,
`formApi.reset(value)` makes the saved values the new clean state. A new kind of
field gets a component in `shared/form/fields.tsx` and an entry in `form.ts`.

## Untitled UI

`shared/components/ui/` is the open-source (MIT) part of Untitled UI, written by
its CLI and never edited; `shared/components/README.md` says how to add a
component. To change how a primitive looks or behaves, wrap it in
`shared/components/` (or in the feature, until a second feature needs it).

The kit is built against `react-aria-components` 1.21 (pinned with `react-aria`
and `react-stately` at the versions it depends on): 1.23 breaks its `Table`
types. Move the three together, and check `pnpm typecheck` after.

## Auth

`shared/auth/auth.ts` is the seam: `getAccessToken()` (sent as the Bearer token
by the client) and `getCurrentUser()`. Its stub matches the backend's dev stub
in `api/shared/infrastructure/auth.py`; wire the real provider in both places.

## Tests

- Next to the code: `*.test.ts(x)`. Route tests sit under `src/routes/`, which
  the router plugin ignores.
- Pure code (mappers, schemas, formatting) gets plain unit tests.
- Queries and routes run against MSW (`src/test/msw/`); an unmocked request
  fails the test. The default handlers answer empty lists; a test adds the data
  it is about with `server.use(...)`, built with `src/test/fixtures.ts`.
- Render through `src/test/render.tsx`: `renderRoute(path)` for a whole page,
  `renderWithProviders` for a component, `renderQueryHook` for a hook.
- Each behaviour gets its happy path and at least one failure: an error, a 404,
  an empty list, a validation message.

## Adding a feature (for a new backend module)

`just new-module <module> <entity>` writes the backend module and its feature
together: `types.ts`, dto, mapper, schema, queries, the table, form, create
dialog, edit form and delete button, `index.ts`, the list and detail pages
under `routes/<entities>/`, their tests, a navigation entry
(`app/navigation.ts`), a default MSW handler (`emptyListHandler`) and a
`build<Entity>Dto` fixture. Its templates live in
`src/scaffold/templates/web/`.

By hand, for a feature over an existing module:

1. `just api-types` after the backend routes exist.
2. `mkdir -p web/src/features/<module>/components` with `types.ts`,
   `<entity>.dto.ts`, `<entity>.mapper.ts`, `<entity>.queries.ts`, `index.ts`
   (plus `<entity>.schema.ts` when it has a form).
3. The pages under `web/src/routes/<path>/`, then `pnpm routes`, and an entry
   in `app/navigation.ts` (the header and the home page list it).
4. Tests: mapper and schema units, a queries test, a route test.
5. `just lint-web` and `just test-web`.
