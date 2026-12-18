import type { OrderStatus } from "@/features/ordering/types";
import { BadgeWithDot } from "@/shared/components/ui/base/badges/badges";

const STATUS_LABEL: Record<OrderStatus, string> = { placed: "Placed", cancelled: "Cancelled" };
const STATUS_COLOR = { placed: "brand", cancelled: "gray" } as const satisfies Record<
  OrderStatus,
  string
>;

export function OrderStatusBadge({ status }: { status: OrderStatus }) {
  return (
    <BadgeWithDot type="pill-color" color={STATUS_COLOR[status]} size="sm">
      {STATUS_LABEL[status]}
    </BadgeWithDot>
  );
}
