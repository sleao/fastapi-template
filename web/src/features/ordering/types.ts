/** The ordering domain on the frontend. Plain TypeScript (domain-types-are-pure). */

export type OrderStatus = "placed" | "cancelled";

export interface Order {
  id: string;
  customerId: string;
  /** A catalog product, referenced by id only, as the backend does. */
  productId: string;
  quantity: number;
  unitPriceCents: number;
  totalCents: number;
  status: OrderStatus;
}

export interface OrderDraft {
  customerId: string;
  productId: string;
  quantity: number;
}

export const isCancellable = (order: Order): boolean => order.status === "placed";
