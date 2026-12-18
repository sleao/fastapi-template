import type { OrderDto, OrderStatusDto, PlaceOrderPayload } from "@/features/ordering/order.dto";
import type { Order, OrderDraft, OrderStatus } from "@/features/ordering/types";

const STATUS_FROM_DTO: Record<OrderStatusDto, OrderStatus> = {
  PLACED: "placed",
  CANCELLED: "cancelled",
};

export function toOrder(orderDto: OrderDto): Order {
  return {
    id: orderDto.id,
    customerId: orderDto.customerId,
    productId: orderDto.productId,
    quantity: orderDto.quantity,
    unitPriceCents: orderDto.unitPriceCents,
    totalCents: orderDto.totalCents,
    status: STATUS_FROM_DTO[orderDto.status],
  };
}

export function toPlaceOrderPayload(draft: OrderDraft): PlaceOrderPayload {
  return { customerId: draft.customerId, productId: draft.productId, quantity: draft.quantity };
}
