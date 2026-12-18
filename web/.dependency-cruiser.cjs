/**
 * The frontend's import contracts: the web counterpart of the import-linter
 * contracts in ../pyproject.toml. `just web-lint-boundaries` runs them; each
 * rule's comment says why it exists. docs/frontend.md has the whole picture.
 *
 * A feature (src/features/<name>/) mirrors a backend module:
 *
 *   index.ts           public façade: the only file another feature or a route imports
 *   types.ts           the feature's domain types (pure TypeScript)
 *   <entity>.dto.ts    wire types, re-exported from the generated OpenAPI schema
 *   <entity>.mapper.ts dto ↔ domain, pure functions
 *   <entity>.queries.ts TanStack Query hooks: the only code that calls the API
 *   components/        UI, speaking domain types only
 */

module.exports = {
  forbidden: [
    {
      name: "no-circular",
      severity: "error",
      comment: "A cycle means two files are really one; merge them or move the shared part down.",
      from: {},
      to: { circular: true },
    },
    {
      name: "feature-through-facade",
      severity: "error",
      comment:
        "A feature reaches another only through its index.ts, as a backend module reaches " +
        "another only through service_layer.queries/commands. Export what you need from there.",
      from: { path: "^src/features/([^/]+)/" },
      to: {
        path: "^src/features/",
        pathNot: ["^src/features/$1/", "^src/features/[^/]+/index\\.ts$"],
      },
    },
    {
      name: "route-through-facade",
      severity: "error",
      comment: "Routes compose features through their index.ts, never their internals.",
      from: { path: "^src/routes/" },
      to: { path: "^src/features/[^/]+/", pathNot: "^src/features/[^/]+/index\\.ts$" },
    },
    {
      name: "shared-knows-no-feature",
      severity: "error",
      comment: "shared/ and app/ are domain-agnostic; a feature import couples them to one domain.",
      from: { path: "^src/(shared|app)/" },
      to: { path: "^src/features/" },
    },
    {
      name: "nothing-imports-a-route",
      severity: "error",
      comment: "Routes are leaves: only the generated route tree imports them.",
      from: { pathNot: "^src/(routes/|routeTree\\.gen\\.ts$)" },
      to: { path: "^src/routes/" },
    },
    {
      name: "domain-types-are-pure",
      severity: "error",
      comment:
        "types.ts is the feature's domain: plain TypeScript, like the backend's domain/. " +
        "No React, no TanStack, no wire types.",
      from: { path: "^src/features/([^/]+)/types\\.ts$" },
      to: { pathNot: "^src/features/$1/types\\.ts$" },
    },
    {
      name: "mappers-are-pure",
      severity: "error",
      comment: "A mapper is a pure transform: no React, no TanStack, no API client.",
      from: { path: "\\.mapper\\.ts$" },
      // pnpm resolves into node_modules/.pnpm/<pkg@version>/node_modules/<pkg>/,
      // so "node_modules/<pkg>/" matches with or without the store in between.
      to: { path: ["node_modules/(react|react-dom|@tanstack)/", "^src/shared/api/client\\.ts$"] },
    },
    {
      name: "only-queries-call-the-api",
      severity: "error",
      comment:
        "Server state lives in <entity>.queries.ts (TanStack Query). A component or route " +
        "that calls the client bypasses the cache, the retries and the invalidation.",
      from: { pathNot: ["\\.queries\\.ts$", "^src/shared/api/"] },
      to: { path: "^src/shared/api/client\\.ts$" },
    },
    {
      name: "wire-types-stay-in-the-data-layer",
      severity: "error",
      comment:
        "Only dto, mapper and queries files see the wire shape; the rest of the app speaks " +
        "the feature's domain types, so an API rename touches one mapper.",
      from: {
        pathNot: ["\\.(dto|mapper|queries)(\\.test)?\\.tsx?$", "^src/shared/api/", "^src/test/"],
      },
      to: { path: ["\\.dto\\.ts$", "^src/shared/api/schema\\.gen\\.ts$"] },
    },
    {
      name: "vendored-ui-is-self-contained",
      severity: "error",
      comment:
        "src/shared/components/ui/ is Untitled UI as its CLI writes it. It must not depend " +
        "on the app, or a re-`add` breaks it. Customise in a wrapper under shared/components/.",
      from: { path: "^src/shared/components/ui/" },
      to: {
        path: "^src/",
        pathNot: [
          "^src/shared/components/ui/",
          "^src/shared/hooks/primitives/",
          "^src/shared/utils/(cx|is-react-component)\\.ts$",
        ],
      },
    },
    {
      name: "not-to-unresolvable",
      severity: "error",
      comment: "This import does not resolve: a typo, or a package missing from package.json.",
      from: {},
      to: { couldNotResolve: true },
    },
  ],
  options: {
    doNotFollow: { path: "node_modules" },
    tsPreCompilationDeps: true,
    tsConfig: { fileName: "tsconfig.app.json" },
    enhancedResolveOptions: {
      exportsFields: ["exports"],
      conditionNames: ["import", "require", "node", "default", "types"],
      mainFields: ["module", "main", "types", "typings"],
    },
  },
};
