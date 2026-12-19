import { ApiError, isNotFoundError } from "@/shared/api/api-error";

describe("ApiError", () => {
  it("reads the detail and code of a domain error body", () => {
    const error = new ApiError(409, { detail: "Number taken", code: "number_taken" });

    expect(error.message).toBe("Number taken");
    expect(error.code).toBe("number_taken");
  });

  it("joins the messages of FastAPI's request validation error", () => {
    const error = new ApiError(422, {
      detail: [{ msg: "Field required" }, { msg: "Input should be > 0" }],
    });

    expect(error.detail).toBe("Field required; Input should be > 0");
  });

  it("falls back to the status when the body says nothing", () => {
    expect(new ApiError(500, "<html>").detail).toBe("Request failed with status 500");
  });

  it("tells a 404 from other failures", () => {
    expect(isNotFoundError(new ApiError(404, {}))).toBe(true);
    expect(isNotFoundError(new ApiError(500, {}))).toBe(false);
    expect(isNotFoundError(new Error("network"))).toBe(false);
  });
});
