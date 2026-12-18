/**
 * Ordering's public façade: the only file a route or another feature imports.
 * The frontend twin of api.ordering's service_layer.queries / commands.
 */

export type { Order, OrderStatus } from "@/features/ordering/types";

export { customerOrdersQueryOptions, useCustomerOrders } from "@/features/ordering/order.queries";

export { OrdersTable } from "@/features/ordering/components/orders-table";
export { PlaceOrderDialog } from "@/features/ordering/components/place-order-dialog";
