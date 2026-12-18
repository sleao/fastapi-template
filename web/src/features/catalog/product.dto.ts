/**
 * The catalog's wire types, straight from the generated OpenAPI schema
 * (`just web-api-types`). Never hand-written: a backend rename breaks tsc here.
 * Only this feature's mapper and queries import them.
 */
import type { components } from "@/shared/api/schema.gen";

export type ProductDto = components["schemas"]["ProductResponse"];
export type ProductListDto = components["schemas"]["ProductListResponse"];
export type ProductStatusDto = components["schemas"]["ProductStatus"];
export type CreateProductPayload = components["schemas"]["CreateProductRequest"];
export type UpdateProductPayload = components["schemas"]["UpdateProductRequest"];
