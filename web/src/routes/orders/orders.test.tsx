import { http, HttpResponse } from "msw";
import { buildOrderDto, buildProductDto } from "@/test/fixtures";
import { server } from "@/test/msw/server";
import { renderRoute, screen, userEvent } from "@/test/render";

describe("/orders", () => {
  it("names each order's product through the catalog", async () => {
    const product = buildProductDto({ name: "Grinder" });
    server.use(
      http.get("*/api/v1/orders", () =>
        HttpResponse.json({ items: [buildOrderDto({ productId: product.id, quantity: 2 })] }),
      ),
      http.get(`*/api/v1/products/${product.id}`, () => HttpResponse.json(product)),
    );

    renderRoute("/orders");

    expect(await screen.findByText("Grinder")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Cancel" })).toBeInTheDocument();
  });

  it("says there are no orders yet", async () => {
    renderRoute("/orders");

    expect(await screen.findByText("No orders yet")).toBeInTheDocument();
  });
});

describe("/orders cancel", () => {
  it("says why a cancel failed instead of failing silently", async () => {
    const product = buildProductDto({ name: "Grinder" });
    server.use(
      http.get("*/api/v1/orders", () =>
        HttpResponse.json({ items: [buildOrderDto({ productId: product.id })] }),
      ),
      http.get(`*/api/v1/products/${product.id}`, () => HttpResponse.json(product)),
      http.post("*/api/v1/orders/:orderId/cancel", () =>
        HttpResponse.json({ detail: "Order is already cancelled" }, { status: 409 }),
      ),
    );
    const user = userEvent.setup();

    renderRoute("/orders");
    await user.click(await screen.findByRole("button", { name: "Cancel" }));

    expect(await screen.findByRole("alert")).toHaveTextContent("Order is already cancelled");
  });
});
