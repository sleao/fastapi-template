import js from "@eslint/js";
import pluginQuery from "@tanstack/eslint-plugin-query";
import prettierConfig from "eslint-config-prettier";
import prettier from "eslint-plugin-prettier";
import reactHooks from "eslint-plugin-react-hooks";
import reactRefresh from "eslint-plugin-react-refresh";
import { defineConfig, globalIgnores } from "eslint/config";
import globals from "globals";
import tseslint from "typescript-eslint";

export default defineConfig([
  globalIgnores([
    "dist",
    "coverage",
    "src/routeTree.gen.ts",
    "src/shared/api/schema.gen.ts",
    // Vendored Untitled UI (see src/shared/components/README.md): never edited,
    // so never linted. tsc still type-checks it.
    "src/shared/components/ui/**",
    "src/shared/hooks/primitives/**",
    "src/shared/utils/cx.ts",
    "src/shared/utils/is-react-component.ts",
  ]),
  {
    files: ["**/*.{ts,tsx,js}"],
    extends: [
      js.configs.recommended,
      tseslint.configs.recommended,
      reactHooks.configs.flat.recommended,
      reactRefresh.configs.vite,
      pluginQuery.configs["flat/recommended"],
      prettierConfig,
    ],
    languageOptions: { ecmaVersion: 2023, globals: globals.browser },
    plugins: { prettier },
    rules: {
      "prettier/prettier": "error",
      // Route files export `Route` beside the component; TanStack Router handles HMR.
      "react-refresh/only-export-components": "off",
      "@typescript-eslint/no-unused-vars": [
        "error",
        { argsIgnorePattern: "^_", varsIgnorePattern: "^_" },
      ],
      // Naming hard rule (CLAUDE.md): full, descriptive identifiers. Counters
      // and coordinates are the only short names allowed.
      "id-length": [
        "error",
        { min: 2, exceptions: ["i", "j", "k", "x", "y", "_"], properties: "never" },
      ],
      complexity: ["error", 15],
    },
  },
  // Module boundaries are dependency-cruiser's job (.dependency-cruiser.cjs);
  // this one stays here because ESLint reports it in the editor as you type.
  {
    files: ["src/shared/**/*.{ts,tsx}", "src/app/**/*.{ts,tsx}"],
    rules: {
      "no-restricted-imports": [
        "error",
        {
          patterns: [
            {
              group: ["@/features/*", "@/features/*/*"],
              message: "shared/ and app/ never import a feature. Move the shared part to shared/.",
            },
          ],
        },
      ],
    },
  },
]);
