# shared/components

Three tiers, highest first. Look in every tier before building a component.

| Tier | What | Edit it? |
| --- | --- | --- |
| `*.tsx` here | The app's own composites (`PageHeader`, the route states) | yes |
| `ui/` | [Untitled UI](https://www.untitledui.com/react) open-source components, vendored by its CLI | **never** |

`ui/` (with `shared/hooks/primitives/` and `shared/utils/cx.ts`) is exactly what
`npx untitledui@latest add <component>` writes, through the aliases in
`web/components.json`. A re-`add` overwrites it, so a change made there is lost.
To change how a primitive looks or behaves, wrap it here and use the wrapper.

Add a component from the kit:

```bash
cd web && npx untitledui@latest add <component> -y
```

The CLI installs its packages with npm; add any it names to `package.json` with
`pnpm add` instead, and delete the `package-lock.json` it leaves. Only the
open-source (MIT) components are used here; the PRO ones need a license.
