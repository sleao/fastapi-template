import { http, HttpResponse } from "msw";
import { buildPageMeta } from "@/test/fixtures";

/**
 * The default answers: empty lists. A test that needs data registers its own
 * handler with `server.use(...)`; `afterEach` removes it (src/test/setup.ts).
 */
export const handlers = [
  http.get("*/api/v1/products", () => HttpResponse.json({ items: [], meta: buildPageMeta(0) })),
  http.get("*/api/v1/orders", () => HttpResponse.json({ items: [] })),
  // [new-module:msw-handlers]
];
