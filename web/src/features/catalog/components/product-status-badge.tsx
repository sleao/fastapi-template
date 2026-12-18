import type { ProductStatus } from "@/features/catalog/types";
import { BadgeWithDot } from "@/shared/components/ui/base/badges/badges";

const STATUS_LABEL: Record<ProductStatus, string> = {
  active: "Active",
  discontinued: "Discontinued",
};

const STATUS_COLOR = {
  active: "success",
  discontinued: "gray",
} as const satisfies Record<ProductStatus, string>;

export function ProductStatusBadge({ status }: { status: ProductStatus }) {
  return (
    <BadgeWithDot type="pill-color" color={STATUS_COLOR[status]} size="sm">
      {STATUS_LABEL[status]}
    </BadgeWithDot>
  );
}
