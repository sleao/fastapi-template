import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { createMemoryHistory, RouterProvider } from "@tanstack/react-router";
import { render, renderHook, type RenderOptions } from "@testing-library/react";
import type { ReactElement, ReactNode } from "react";
import { createAppRouter } from "@/app/router";

/** A fresh cache per test, without retries, so a failure shows at once. */
export function createTestQueryClient() {
  return new QueryClient({
    defaultOptions: { queries: { retry: false, gcTime: Infinity }, mutations: { retry: false } },
  });
}

function withQueryClient(queryClient: QueryClient) {
  return function Wrapper({ children }: { children: ReactNode }) {
    return <QueryClientProvider client={queryClient}>{children}</QueryClientProvider>;
  };
}

/** Renders a component that needs the query cache but not the router. */
export function renderWithProviders(ui: ReactElement, options?: RenderOptions) {
  const queryClient = createTestQueryClient();
  return { queryClient, ...render(ui, { wrapper: withQueryClient(queryClient), ...options }) };
}

/** Runs a hook (a query or mutation) against a fresh cache. */
export function renderQueryHook<Result>(hook: () => Result) {
  const queryClient = createTestQueryClient();
  return { queryClient, ...renderHook(hook, { wrapper: withQueryClient(queryClient) }) };
}

/** Renders the whole app at `path`: routes, loaders, providers. */
export function renderRoute(path: string) {
  const queryClient = createTestQueryClient();
  const router = createAppRouter(queryClient, createMemoryHistory({ initialEntries: [path] }));
  const Wrapper = withQueryClient(queryClient);
  return {
    queryClient,
    router,
    ...render(
      <Wrapper>
        <RouterProvider router={router} />
      </Wrapper>,
    ),
  };
}

export * from "@testing-library/react";
export { default as userEvent } from "@testing-library/user-event";
