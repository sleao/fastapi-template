import { QueryClient } from "@tanstack/react-query";
import { isApiError } from "@/shared/api/api-error";

/** Retries for a request that may succeed on a second try. */
const MAX_TRANSIENT_RETRIES = 2;

/**
 * Retry what can recover (no response at all, a 5xx, a throttle, a request
 * timeout) and nothing else. A 403, 404 or 422 fails the same way every time,
 * so retrying it only delays the error the user needs to see.
 */
export function shouldRetryQuery(failureCount: number, error: unknown): boolean {
  if (!isApiError(error)) return failureCount < MAX_TRANSIENT_RETRIES; // network failure
  const { status } = error;
  if (status === 408 || status === 429 || status >= 500) {
    return failureCount < MAX_TRANSIENT_RETRIES;
  }
  return false;
}

export const createQueryClient = () =>
  new QueryClient({
    defaultOptions: {
      queries: {
        retry: shouldRetryQuery,
        refetchOnWindowFocus: false,
        staleTime: 60 * 1000,
      },
    },
  });
