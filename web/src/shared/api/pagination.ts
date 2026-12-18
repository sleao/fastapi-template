import type { components } from "@/shared/api/schema.gen";

/** The backend's `PaginationMeta`, on every paged list response. */
export type PaginationMetaDto = components["schemas"]["PaginationMeta"];

/** One page of a list, in the frontend's terms. */
export interface Page<Item> {
  items: Item[];
  page: number;
  perPage: number;
  total: number;
  pageCount: number;
}

/** Maps a paged response (`{ items, meta }`) to a `Page`, mapping each item. */
export function toPage<ItemDto, Item>(
  response: { items: ItemDto[]; meta: PaginationMetaDto },
  toItem: (itemDto: ItemDto) => Item,
): Page<Item> {
  const { page, perPage, total } = response.meta;
  return {
    items: response.items.map(toItem),
    page,
    perPage,
    total,
    pageCount: Math.max(1, Math.ceil(total / perPage)),
  };
}
