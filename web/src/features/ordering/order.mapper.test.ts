import { toOrder } from "@/features/ordering/order.mapper";
import { isCancellable } from "@/features/ordering/types";

const orderDto = {
  id: "c0a8012e-0000-4000-8000-000000000001",
  customerId: "00000000-0000-0000-0000-000000000001",
  productId: "7f1c0a52-3a43-4a8e-9a0f-1f4b2a1f9e10",
  quantity: 2,
  unitPriceCents: 1890,
  totalCents: 3780,
  status: "PLACED" as const,
};

describe("toOrder", () => {
  it("maps a placed order, which can still be cancelled", () => {
    const order = toOrder(orderDto);

    expect(order.status).toBe("placed");
    expect(isCancellable(order)).toBe(true);
  });

  it("maps a cancelled order, which can't be cancelled again", () => {
    const order = toOrder({ ...orderDto, status: "CANCELLED" });

    expect(isCancellable(order)).toBe(false);
  });
});
