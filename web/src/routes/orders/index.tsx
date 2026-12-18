import { createFileRoute } from "@tanstack/react-router";
import {
  customerOrdersQueryOptions,
  OrdersTable,
  PlaceOrderDialog,
  useCustomerOrders,
} from "@/features/ordering";
import { getCurrentUser } from "@/shared/auth/auth";
import { useCurrentUser } from "@/shared/auth/use-current-user";
import { PageHeader } from "@/shared/components/page-header";
import { EmptyListState, LoadErrorState, RouteLoadingState } from "@/shared/components/route-state";

export const Route = createFileRoute("/orders/")({
  loader: ({ context: { queryClient } }) =>
    queryClient.prefetchQuery(customerOrdersQueryOptions(getCurrentUser().id)),
  component: OrdersPage,
});

function OrdersPage() {
  const currentUser = useCurrentUser();
  const { data: orders, isPending, isError, error, refetch } = useCustomerOrders(currentUser.id);

  return (
    <>
      <PageHeader
        title="Orders"
        description="The orders you placed."
        actions={<PlaceOrderDialog customerId={currentUser.id} />}
      />
      {renderOrders()}
    </>
  );

  function renderOrders() {
    if (isPending) return <RouteLoadingState label="Loading orders" />;
    if (isError) return <LoadErrorState error={error} onRetry={() => void refetch()} />;
    if (orders.length === 0) {
      return <EmptyListState title="No orders yet" description="Place one to see it here." />;
    }
    return (
      <div className="overflow-hidden rounded-xl ring-1 ring-secondary">
        <OrdersTable orders={orders} />
      </div>
    );
  }
}
