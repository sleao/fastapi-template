import { ApiError } from "@/shared/api/api-error";
import { shouldRetryQuery } from "@/shared/api/query-client";

describe("shouldRetryQuery", () => {
  it("retries a server error twice, then gives up", () => {
    const serverError = new ApiError(503, {});

    expect(shouldRetryQuery(0, serverError)).toBe(true);
    expect(shouldRetryQuery(1, serverError)).toBe(true);
    expect(shouldRetryQuery(2, serverError)).toBe(false);
  });

  it("never retries an error that fails the same way every time", () => {
    for (const status of [400, 403, 404, 409, 422]) {
      expect(shouldRetryQuery(0, new ApiError(status, {}))).toBe(false);
    }
  });

  it("retries a request that never got an answer", () => {
    expect(shouldRetryQuery(0, new TypeError("Failed to fetch"))).toBe(true);
  });
});
