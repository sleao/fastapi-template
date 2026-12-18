import { useRouter, type NavigateOptions, type ToOptions } from "@tanstack/react-router";
import type { ReactNode } from "react";
import { RouterProvider } from "react-aria-components";

declare module "react-aria-components" {
  interface RouterConfig {
    href: ToOptions["to"] | (string & {});
    routerOptions: Omit<NavigateOptions, keyof ToOptions>;
  }
}

/**
 * Lets every react-aria link (Untitled UI's `Button href`, a table row's
 * `href`) navigate through TanStack Router instead of reloading the page.
 */
export function AriaRouterProvider({ children }: { children: ReactNode }) {
  const router = useRouter();
  return (
    <RouterProvider
      navigate={(to, options) => router.navigate({ ...options, to: to as ToOptions["to"] })}
      useHref={(to) => router.buildLocation({ to: to as ToOptions["to"] }).href}
    >
      {children}
    </RouterProvider>
  );
}
