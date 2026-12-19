/**
 * Wire-shaped test data (the API's DTOs), for MSW handlers. Each builder takes
 * overrides, so a test states only what it is about.
 */
import type { components } from "@/shared/api/schema.gen";

type PaginationMetaDto = components["schemas"]["PaginationMeta"];

export function buildPageMeta(total: number, page = 1, perPage = 10): PaginationMetaDto {
  const hasNextPage = page * perPage < total;
  return { page, perPage, total, hasNextPage, nextPage: hasNextPage ? page + 1 : null };
}

// [new-module:fixtures]
