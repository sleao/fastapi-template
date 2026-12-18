/**
 * The catalog's domain on the frontend: what the screens reason about.
 * Plain TypeScript, no React, no wire types (dependency-cruiser:
 * domain-types-are-pure). The mapper builds these from the API's DTOs.
 */

export type ProductStatus = "active" | "discontinued";

export interface Product {
  id: string;
  name: string;
  sku: string;
  priceCents: number;
  status: ProductStatus;
  description: string | null;
}

/** What creating a product takes. */
export interface ProductDraft {
  name: string;
  sku: string;
  priceCents: number;
  description: string | null;
}

/** A partial edit; the SKU is fixed once created. */
export type ProductChanges = Partial<Pick<ProductDraft, "name" | "priceCents" | "description">>;

export interface ProductListFilters {
  page: number;
  perPage: number;
  search?: string;
}

/** A discontinued product stays listed but can't be ordered. */
export const isOrderable = (product: Product): boolean => product.status === "active";
