import { http, HttpResponse } from "msw";
import { buildPageMeta, buildProductDto } from "@/test/fixtures";
import { server } from "@/test/msw/server";
import { renderRoute, screen } from "@/test/render";

describe("/products", () => {
  it("lists the catalog's products", async () => {
    server.use(
      http.get("*/api/v1/products", () =>
        HttpResponse.json({
          items: [buildProductDto({ name: "Espresso beans", priceCents: 1890 })],
          meta: buildPageMeta(1),
        }),
      ),
    );

    renderRoute("/products");

    expect(await screen.findByText("Espresso beans")).toBeInTheDocument();
    expect(screen.getByText("$18.90")).toBeInTheDocument();
  });

  it("says the catalog is empty instead of showing an empty table", async () => {
    renderRoute("/products");

    expect(await screen.findByText("No products yet")).toBeInTheDocument();
  });

  it("offers a retry when the list fails to load", async () => {
    server.use(
      http.get("*/api/v1/products", () => HttpResponse.json({ detail: "Boom" }, { status: 500 })),
    );

    renderRoute("/products");

    expect(await screen.findByText("Couldn't load this")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Try again" })).toBeInTheDocument();
  });
});

describe("/products/$productId", () => {
  it("tells a missing product apart from a failed load", async () => {
    server.use(
      http.get("*/api/v1/products/:productId", () =>
        HttpResponse.json({ detail: "Product not found" }, { status: 404 }),
      ),
    );

    renderRoute("/products/does-not-exist");

    expect(await screen.findByText("Product not found")).toBeInTheDocument();
  });
});
