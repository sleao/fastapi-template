import { queryOptions, useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { toOrder, toPlaceOrderPayload } from "@/features/ordering/order.mapper";
import type { OrderDraft } from "@/features/ordering/types";
import { apiClient, unwrap } from "@/shared/api/client";

export const orderKeys = {
  all: ["orders"] as const,
  ofCustomer: (customerId: string) => [...orderKeys.all, "customer", customerId] as const,
};

const LIST_STALE_TIME = 5 * 60 * 1000;

export const customerOrdersQueryOptions = (customerId: string) =>
  queryOptions({
    queryKey: orderKeys.ofCustomer(customerId),
    queryFn: async () => {
      const response = unwrap(
        await apiClient.GET("/orders", { params: { query: { customer_id: customerId } } }),
      );
      return response.items.map(toOrder);
    },
    staleTime: LIST_STALE_TIME,
  });

export function useCustomerOrders(customerId: string) {
  return useQuery(customerOrdersQueryOptions(customerId));
}

export function usePlaceOrder() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async (draft: OrderDraft) =>
      toOrder(unwrap(await apiClient.POST("/orders", { body: toPlaceOrderPayload(draft) }))),
    onSuccess: (order) =>
      queryClient.invalidateQueries({ queryKey: orderKeys.ofCustomer(order.customerId) }),
  });
}

export function useCancelOrder() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async (orderId: string) =>
      toOrder(
        unwrap(
          await apiClient.POST("/orders/{order_id}/cancel", {
            params: { path: { order_id: orderId } },
          }),
        ),
      ),
    onSuccess: (order) =>
      queryClient.invalidateQueries({ queryKey: orderKeys.ofCustomer(order.customerId) }),
  });
}
