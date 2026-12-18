import { useProduct } from "@/features/catalog/product.queries";

/**
 * A product's name, given its id: what another feature shows for a product it
 * only references by id (an order line). Each id is one cached query, shared by
 * every row that names the same product.
 */
export function ProductName({ productId }: { productId: string }) {
  const { data: product, isPending, isError } = useProduct(productId);
  if (isPending) return <span className="text-quaternary">Loading…</span>;
  if (isError) return <span className="text-tertiary">Unknown product</span>;
  return <span>{product.name}</span>;
}
