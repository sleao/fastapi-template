import { ReactQueryDevtools } from "@tanstack/react-query-devtools";
import { createRootRouteWithContext, Outlet } from "@tanstack/react-router";
import { TanStackRouterDevtools } from "@tanstack/react-router-devtools";
import { AppShell } from "@/app/app-shell";
import { AriaRouterProvider } from "@/app/providers/aria-router-provider";
import type { RouterContext } from "@/app/router-context";
import { RouteNotFoundState } from "@/shared/components/route-state";

export const Route = createRootRouteWithContext<RouterContext>()({
  component: RootLayout,
  notFoundComponent: () => (
    <RouteNotFoundState title="Page not found" backHref="/" backLabel="Go home" />
  ),
});

function RootLayout() {
  return (
    <AriaRouterProvider>
      <AppShell>
        <Outlet />
      </AppShell>
      {import.meta.env.DEV && import.meta.env.MODE !== "test" && (
        <>
          <TanStackRouterDevtools position="bottom-right" />
          <ReactQueryDevtools buttonPosition="bottom-left" />
        </>
      )}
    </AriaRouterProvider>
  );
}
