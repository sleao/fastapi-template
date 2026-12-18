import {
  keepPreviousData,
  queryOptions,
  useMutation,
  useQuery,
  useQueryClient,
} from "@tanstack/react-query";
import {
  toCreateProductPayload,
  toProduct,
  toUpdateProductPayload,
} from "@/features/catalog/product.mapper";
import type {
  Product,
  ProductChanges,
  ProductDraft,
  ProductListFilters,
} from "@/features/catalog/types";
import { apiClient, unwrap } from "@/shared/api/client";
import { toPage } from "@/shared/api/pagination";

/** Every product query key, so invalidation can target a list or one record. */
export const productKeys = {
  all: ["products"] as const,
  lists: () => [...productKeys.all, "list"] as const,
  list: (filters: ProductListFilters) => [...productKeys.lists(), filters] as const,
  detail: (productId: string) => [...productKeys.all, "detail", productId] as const,
};

const LIST_STALE_TIME = 5 * 60 * 1000;
const DETAIL_STALE_TIME = 30 * 1000;

export const productListQueryOptions = (filters: ProductListFilters) =>
  queryOptions({
    queryKey: productKeys.list(filters),
    queryFn: async () => {
      const response = unwrap(
        await apiClient.GET("/products", {
          params: {
            query: {
              page: filters.page,
              perPage: filters.perPage,
              ...(filters.search ? { search: filters.search } : {}),
            },
          },
        }),
      );
      return toPage(response, toProduct);
    },
    staleTime: LIST_STALE_TIME,
  });

export const productQueryOptions = (productId: string) =>
  queryOptions({
    queryKey: productKeys.detail(productId),
    queryFn: async () =>
      toProduct(
        unwrap(
          await apiClient.GET("/products/{product_id}", {
            params: { path: { product_id: productId } },
          }),
        ),
      ),
    staleTime: DETAIL_STALE_TIME,
  });

/** One page of products; keeps the previous page on screen while the next loads. */
export function useProducts(filters: ProductListFilters) {
  return useQuery({ ...productListQueryOptions(filters), placeholderData: keepPreviousData });
}

export function useProduct(productId: string) {
  return useQuery(productQueryOptions(productId));
}

/** Writes the saved product into its detail cache and refreshes every list. */
function useStoreProduct() {
  const queryClient = useQueryClient();
  return (product: Product) => {
    queryClient.setQueryData(productKeys.detail(product.id), product);
    return queryClient.invalidateQueries({ queryKey: productKeys.lists() });
  };
}

export function useCreateProduct() {
  const storeProduct = useStoreProduct();
  return useMutation({
    mutationFn: async (draft: ProductDraft) =>
      toProduct(unwrap(await apiClient.POST("/products", { body: toCreateProductPayload(draft) }))),
    onSuccess: storeProduct,
  });
}

export function useUpdateProduct(productId: string) {
  const storeProduct = useStoreProduct();
  return useMutation({
    mutationFn: async (changes: ProductChanges) =>
      toProduct(
        unwrap(
          await apiClient.PATCH("/products/{product_id}", {
            params: { path: { product_id: productId } },
            body: toUpdateProductPayload(changes),
          }),
        ),
      ),
    onSuccess: storeProduct,
  });
}

export function useDiscontinueProduct(productId: string) {
  const storeProduct = useStoreProduct();
  return useMutation({
    mutationFn: async () =>
      toProduct(
        unwrap(
          await apiClient.POST("/products/{product_id}/discontinue", {
            params: { path: { product_id: productId } },
          }),
        ),
      ),
    onSuccess: storeProduct,
  });
}
