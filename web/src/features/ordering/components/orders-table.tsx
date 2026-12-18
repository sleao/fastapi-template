import { ProductName } from "@/features/catalog";
import { OrderStatusBadge } from "@/features/ordering/components/order-status-badge";
import { useCancelOrder } from "@/features/ordering/order.queries";
import { isCancellable, type Order } from "@/features/ordering/types";
import { ErrorMessage } from "@/shared/components/error-message";
import { Table } from "@/shared/components/ui/application/table/table";
import { Button } from "@/shared/components/ui/base/buttons/button";
import { formatCents } from "@/shared/utils/format";

/**
 * The customer's orders. The product column comes from the catalog through
 * its façade (`ProductName`): ordering stores the product id only.
 */
export function OrdersTable({ orders }: { orders: Order[] }) {
  const {
    mutate: cancelOrder,
    isPending,
    variables: cancellingOrderId,
    error: cancelError,
  } = useCancelOrder();
  return (
    <>
      {cancelError && (
        <div className="border-b border-secondary px-6 py-3">
          <ErrorMessage error={cancelError} />
        </div>
      )}
      <Table aria-label="Orders">
        <Table.Header>
          <Table.Head id="product" label="Product" isRowHeader />
          <Table.Head id="quantity" label="Quantity" className="text-right max-md:hidden" />
          <Table.Head id="total" label="Total" className="text-right" />
          <Table.Head id="status" label="Status" />
          <Table.Head id="actions" />
        </Table.Header>
        <Table.Body items={orders}>
          {(order) => (
            <Table.Row id={order.id}>
              <Table.Cell className="font-medium text-primary">
                <ProductName productId={order.productId} />
              </Table.Cell>
              <Table.Cell className="text-right tabular-nums max-md:hidden">
                {order.quantity}
              </Table.Cell>
              <Table.Cell className="text-right whitespace-nowrap tabular-nums">
                {formatCents(order.totalCents)}
              </Table.Cell>
              <Table.Cell>
                <OrderStatusBadge status={order.status} />
              </Table.Cell>
              <Table.Cell className="text-right">
                {isCancellable(order) && (
                  <Button
                    color="link-gray"
                    size="sm"
                    isLoading={isPending && cancellingOrderId === order.id}
                    onClick={() => cancelOrder(order.id)}
                  >
                    Cancel
                  </Button>
                )}
              </Table.Cell>
            </Table.Row>
          )}
        </Table.Body>
      </Table>
    </>
  );
}
