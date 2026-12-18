import { ProductForm } from "@/features/catalog/components/product-form";
import { toProductFormValues } from "@/features/catalog/product.schema";
import { useUpdateProduct } from "@/features/catalog/product.queries";
import type { Product } from "@/features/catalog/types";

/** The product's editable fields, saved with a PATCH. */
export function EditProductForm({ product }: { product: Product }) {
  const { mutateAsync: updateProduct, error } = useUpdateProduct(product.id);
  return (
    <ProductForm
      defaultValues={toProductFormValues(product)}
      submitLabel="Save changes"
      isSkuEditable={false}
      error={error}
      onSubmit={(draft) =>
        updateProduct({
          name: draft.name,
          priceCents: draft.priceCents,
          description: draft.description,
        })
      }
    />
  );
}
