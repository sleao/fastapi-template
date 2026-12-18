/** Ordering's wire types, from the generated OpenAPI schema. Never hand-written. */
import type { components } from "@/shared/api/schema.gen";

export type OrderDto = components["schemas"]["OrderResponse"];
export type OrderStatusDto = components["schemas"]["OrderStatus"];
export type PlaceOrderPayload = components["schemas"]["PlaceOrderRequest"];
