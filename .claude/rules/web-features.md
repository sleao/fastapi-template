---
paths:
  - "web/src/features/**"
  - "web/src/routes/**"
  - "web/src/test/**"
---

# Web features and routes

Applies to `web/src/features/**` and `web/src/routes/**`. The whole design is in
`docs/frontend.md`; read it before adding a feature.

- A feature mirrors a backend module. Others reach it through its `index.ts`
  façade only; export there what a route or another feature needs.
- `types.ts` is the domain: pure TypeScript. Components and routes speak these
  types; the wire shape stays in `*.dto.ts`, `*.mapper.ts`, `*.queries.ts`.
- `*.dto.ts` re-exports from `shared/api/schema.gen.ts`. After a backend route
  or schema change, run `just api-types`; map enums through an exhaustive
  `Record<DtoEnum, DomainEnum>`.
- Server state lives in `<entity>.queries.ts`: key factory, `queryOptions`,
  hooks, mutations calling `unwrap(await apiClient.<METHOD>(...))`. A mutation
  writes the saved record to its detail key and invalidates the lists.
- A route's loader only prefetches; the component renders one route state
  (`shared/components/route-state.tsx`): loading, not found
  (`isNotFoundError`), load error with retry, or empty. A failed mutation shows
  `ErrorMessage` where the user acted.
- Forms use `useAppForm` with one Zod schema for `onBlur` and `onSubmit`; the
  feature's `<entity>.schema.ts` converts form strings to the domain.
- Tests run against MSW: add a test's data with `server.use(...)` and
  `test/fixtures.ts`, render with `test/render.tsx`, and cover a failure path
  beside the happy one.
