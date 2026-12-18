/**
 * The catalog's public façade: the only file a route or another feature
 * imports (dependency-cruiser: feature-through-facade, route-through-facade).
 * The frontend twin of api.catalog's service_layer.queries / commands.
 * Export here only what someone outside the feature needs.
 */

export type { Product, ProductStatus } from "@/features/catalog/types";
export { isOrderable } from "@/features/catalog/types";

export {
  productListQueryOptions,
  productQueryOptions,
  useProduct,
  useProducts,
} from "@/features/catalog/product.queries";

export { CreateProductDialog } from "@/features/catalog/components/create-product-dialog";
export { DiscontinueProductButton } from "@/features/catalog/components/discontinue-product-button";
export { EditProductForm } from "@/features/catalog/components/edit-product-form";
export { ProductName } from "@/features/catalog/components/product-name";
export { ProductSelect } from "@/features/catalog/components/product-select";
export { ProductStatusBadge } from "@/features/catalog/components/product-status-badge";
export { ProductsTable } from "@/features/catalog/components/products-table";
