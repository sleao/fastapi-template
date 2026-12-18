/**
 * A failed API call, as the client raises it. The backend translates every
 * `DomainError` to a status with a `{ detail, ...payload }` body
 * (api/entrypoints/_error_handlers.py); `code` is the optional stable
 * machine-readable payload key a client can branch on.
 */
export class ApiError extends Error {
  readonly status: number;
  readonly detail: string;
  readonly code: string | undefined;

  constructor(status: number, body: unknown) {
    const detail = readDetail(body) ?? `Request failed with status ${status}`;
    super(detail);
    this.name = "ApiError";
    this.status = status;
    this.detail = detail;
    this.code = readCode(body);
  }
}

function readDetail(body: unknown): string | undefined {
  if (typeof body !== "object" || body === null || !("detail" in body)) return undefined;
  const { detail } = body;
  if (typeof detail === "string") return detail;
  // FastAPI's own 422 for a malformed request: a list of { loc, msg }.
  if (Array.isArray(detail)) {
    return detail
      .map((issue) => (typeof issue === "object" && issue && "msg" in issue ? issue.msg : ""))
      .filter(Boolean)
      .join("; ");
  }
  return undefined;
}

function readCode(body: unknown): string | undefined {
  if (typeof body !== "object" || body === null || !("code" in body)) return undefined;
  return typeof body.code === "string" ? body.code : undefined;
}

export const isApiError = (error: unknown): error is ApiError => error instanceof ApiError;
export const isNotFoundError = (error: unknown) => isApiError(error) && error.status === 404;
export const isForbiddenError = (error: unknown) => isApiError(error) && error.status === 403;
export const isConflictError = (error: unknown) => isApiError(error) && error.status === 409;
