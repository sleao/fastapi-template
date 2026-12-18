---
paths:
  - "web/src/shared/components/**"
  - "web/src/features/**/components/**"
  - "web/src/routes/**/*.tsx"
---

# Web UI components

Applies to UI under `web/src/`.

- Build from what exists, in this order: `shared/components/*.tsx` (the app's
  composites), then the vendored Untitled UI in `shared/components/ui/`
  (`ls` its `base/` and `application/` folders), then the free kit
  (`cd web && npx untitledui@latest add <name> -y`, then `pnpm add` the
  packages it names and delete its `package-lock.json`).
- `shared/components/ui/` stays exactly as the CLI writes it. Customise by
  wrapping: a component in the feature, promoted to `shared/components/` once a
  second feature uses it.
- Icons come from `@untitledui/icons`.
- Tailwind class names are static strings; pick between variants with a lookup
  map of full class strings (`STATUS_COLOR` in `product-status-badge.tsx`).
- Money and numbers are written through `shared/utils/format.ts`.
- Tables hide secondary columns below `md` (`max-md:hidden`) so a phone shows
  every remaining column without a horizontal scroll.
