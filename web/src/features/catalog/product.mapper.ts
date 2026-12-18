import type {
  CreateProductPayload,
  ProductDto,
  ProductStatusDto,
  UpdateProductPayload,
} from "@/features/catalog/product.dto";
import type {
  Product,
  ProductChanges,
  ProductDraft,
  ProductStatus,
} from "@/features/catalog/types";

/** Exhaustive: a status the backend adds fails tsc here until it is mapped. */
const STATUS_FROM_DTO: Record<ProductStatusDto, ProductStatus> = {
  ACTIVE: "active",
  DISCONTINUED: "discontinued",
};

export function toProduct(productDto: ProductDto): Product {
  return {
    id: productDto.id,
    name: productDto.name,
    sku: productDto.sku,
    priceCents: productDto.priceCents,
    status: STATUS_FROM_DTO[productDto.status],
    description: productDto.description,
  };
}

export function toCreateProductPayload(draft: ProductDraft): CreateProductPayload {
  return {
    name: draft.name,
    sku: draft.sku,
    priceCents: draft.priceCents,
    description: draft.description,
  };
}

/**
 * Only the keys present are sent: the backend's PATCH applies exactly the
 * fields set (`model_fields_set`), so an absent key keeps its value and an
 * explicit `null` clears it.
 */
export function toUpdateProductPayload(changes: ProductChanges): UpdateProductPayload {
  const payload: UpdateProductPayload = {};
  if (changes.name !== undefined) payload.name = changes.name;
  if (changes.priceCents !== undefined) payload.priceCents = changes.priceCents;
  if (changes.description !== undefined) payload.description = changes.description;
  return payload;
}
