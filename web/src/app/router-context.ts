import type { QueryClient } from "@tanstack/react-query";

/**
 * What every route's loader receives as `context`. Its own file, so the root
 * route can import it without importing the router (which imports the routes).
 */
export interface RouterContext {
  queryClient: QueryClient;
}
