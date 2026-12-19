import { http, HttpResponse, type HttpHandler } from "msw";
import { buildPageMeta } from "@/test/fixtures";

/** Answers a list endpoint with an empty page. */
export function emptyListHandler(path: string): HttpHandler {
  return http.get(path, () => HttpResponse.json({ items: [], meta: buildPageMeta(0) }));
}

/**
 * The default answers: empty lists. A test that needs data registers its own
 * handler with `server.use(...)`; `afterEach` removes it (src/test/setup.ts).
 */
export const handlers: HttpHandler[] = [
  // [new-module:msw-handlers]
];
