import { useDiscontinueProduct } from "@/features/catalog/product.queries";
import { isOrderable, type Product } from "@/features/catalog/types";
import { ErrorMessage } from "@/shared/components/error-message";
import { Button } from "@/shared/components/ui/base/buttons/button";

/** Takes the product off sale. Orders already placed are unaffected. */
export function DiscontinueProductButton({ product }: { product: Product }) {
  const { mutate: discontinueProduct, isPending, error } = useDiscontinueProduct(product.id);
  if (!isOrderable(product)) return null;
  return (
    <div className="flex flex-col items-end gap-1">
      <Button
        color="secondary-destructive"
        isLoading={isPending}
        onClick={() => discontinueProduct()}
      >
        Discontinue
      </Button>
      <ErrorMessage error={error} />
    </div>
  );
}
