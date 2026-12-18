import createClient, { type Middleware } from "openapi-fetch";
import { ApiError } from "@/shared/api/api-error";
import type { paths } from "@/shared/api/schema.gen";
import { getAccessToken } from "@/shared/auth/auth";

/**
 * The one HTTP client, typed end to end by the OpenAPI schema
 * (schema.gen.ts, regenerated with `just web-api-types`). Only
 * `<entity>.queries.ts` files import it (dependency-cruiser enforces it).
 *
 * Paths are relative to /api/v1, the backend's root_path; in dev Vite proxies
 * /api to the API, in production the reverse proxy does.
 */
export const apiClient = createClient<paths>({
  baseUrl: `${window.location.origin}/api/v1`,
  // Look `fetch` up on every request instead of capturing it now, so whatever
  // patches it later (MSW in tests, a tracing SDK) is seen.
  fetch: (request) => globalThis.fetch(request),
});

const authMiddleware: Middleware = {
  async onRequest({ request }) {
    const token = await getAccessToken();
    if (token) request.headers.set("Authorization", `Bearer ${token}`);
    return request;
  },
};

apiClient.use(authMiddleware);

/**
 * Unwraps an openapi-fetch result: the data on success, an `ApiError` thrown
 * otherwise, so TanStack Query sees a failure it can retry or show.
 *
 *     const product = unwrap(await apiClient.GET("/products/{product_id}", …));
 */
export function unwrap<Data>(result: { data?: Data; error?: unknown; response: Response }): Data {
  if (result.response.ok && result.data !== undefined) return result.data;
  if (result.response.ok && result.response.status === 204) return undefined as Data;
  throw new ApiError(result.response.status, result.error);
}
