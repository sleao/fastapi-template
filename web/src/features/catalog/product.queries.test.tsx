import { http, HttpResponse } from "msw";
import { useProduct, useProducts } from "@/features/catalog/product.queries";
import { isNotFoundError } from "@/shared/api/api-error";
import { buildPageMeta, buildProductDto } from "@/test/fixtures";
import { server } from "@/test/msw/server";
import { renderQueryHook, waitFor } from "@/test/render";

describe("useProducts", () => {
  it("maps a page of products to the domain", async () => {
    server.use(
      http.get("*/api/v1/products", () =>
        HttpResponse.json({
          items: [buildProductDto({ name: "Mug", status: "DISCONTINUED" })],
          meta: buildPageMeta(21),
        }),
      ),
    );

    const { result } = renderQueryHook(() => useProducts({ page: 1, perPage: 10 }));

    await waitFor(() => expect(result.current.isSuccess).toBe(true));
    expect(result.current.data?.items[0]).toMatchObject({ name: "Mug", status: "discontinued" });
    expect(result.current.data?.pageCount).toBe(3);
  });

  it("sends the search and paging as query parameters", async () => {
    let requestedUrl: URL | undefined;
    server.use(
      http.get("*/api/v1/products", ({ request }) => {
        requestedUrl = new URL(request.url);
        return HttpResponse.json({ items: [], meta: buildPageMeta(0) });
      }),
    );

    const { result } = renderQueryHook(() => useProducts({ page: 2, perPage: 25, search: "mug" }));

    await waitFor(() => expect(result.current.isSuccess).toBe(true));
    expect(requestedUrl?.searchParams.get("search")).toBe("mug");
    expect(requestedUrl?.searchParams.get("perPage")).toBe("25");
  });
});

describe("useProduct", () => {
  it("fails with a not-found error the screen can tell apart", async () => {
    server.use(
      http.get("*/api/v1/products/:productId", () =>
        HttpResponse.json({ detail: "Product not found" }, { status: 404 }),
      ),
    );

    const { result } = renderQueryHook(() => useProduct("missing"));

    await waitFor(() => expect(result.current.isError).toBe(true));
    expect(isNotFoundError(result.current.error)).toBe(true);
  });
});
