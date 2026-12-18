/**
 * Wire-shaped test data (the API's DTOs), for MSW handlers. Each builder takes
 * overrides, so a test states only what it is about.
 */
import type { components } from "@/shared/api/schema.gen";

type ProductDto = components["schemas"]["ProductResponse"];
type OrderDto = components["schemas"]["OrderResponse"];
type PaginationMetaDto = components["schemas"]["PaginationMeta"];

export const DEV_CUSTOMER_ID = "00000000-0000-0000-0000-000000000001";

export function buildProductDto(overrides: Partial<ProductDto> = {}): ProductDto {
  return {
    id: crypto.randomUUID(),
    name: "Espresso beans",
    sku: "BEAN-001",
    priceCents: 1890,
    status: "ACTIVE",
    description: null,
    ...overrides,
  };
}

export function buildOrderDto(overrides: Partial<OrderDto> = {}): OrderDto {
  return {
    id: crypto.randomUUID(),
    customerId: DEV_CUSTOMER_ID,
    productId: crypto.randomUUID(),
    quantity: 1,
    unitPriceCents: 1890,
    totalCents: 1890,
    status: "PLACED",
    ...overrides,
  };
}

export function buildPageMeta(total: number, page = 1, perPage = 10): PaginationMetaDto {
  const hasNextPage = page * perPage < total;
  return { page, perPage, total, hasNextPage, nextPage: hasNextPage ? page + 1 : null };
}

// [new-module:fixtures]
