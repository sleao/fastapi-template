import { createFileRoute, useNavigate } from "@tanstack/react-router";
import { SearchLg } from "@untitledui/icons";
import { z } from "zod";
import {
  CreateProductDialog,
  productListQueryOptions,
  ProductsTable,
  useProducts,
} from "@/features/catalog";
import { PageHeader } from "@/shared/components/page-header";
import { EmptyListState, LoadErrorState, RouteLoadingState } from "@/shared/components/route-state";
import { PaginationCardMinimal } from "@/shared/components/ui/application/pagination/pagination";
import { Input } from "@/shared/components/ui/base/input/input";

/** The list's state lives in the URL, so a filtered page can be linked and reloaded. */
const productListSearchSchema = z.object({
  page: z.number().int().min(1).default(1).catch(1),
  perPage: z.number().int().min(1).max(100).default(10).catch(10),
  search: z.string().default("").catch(""),
});

export const Route = createFileRoute("/products/")({
  validateSearch: productListSearchSchema,
  loaderDeps: ({ search }) => search,
  // Prefetch only: the component renders loading and error itself (route states).
  loader: ({ context: { queryClient }, deps }) =>
    queryClient.prefetchQuery(productListQueryOptions(deps)),
  component: ProductsPage,
});

function ProductsPage() {
  const filters = Route.useSearch();
  const navigate = useNavigate({ from: Route.fullPath });
  const { data: page, isPending, isError, error, refetch } = useProducts(filters);

  const setSearch = (search: string) =>
    navigate({ search: (previous) => ({ ...previous, search, page: 1 }), replace: true });
  const setPage = (pageNumber: number) =>
    navigate({ search: (previous) => ({ ...previous, page: pageNumber }) });

  return (
    <>
      <PageHeader
        title="Products"
        description="Everything in the catalog, active or discontinued."
        actions={
          <CreateProductDialog
            onCreated={(product) =>
              navigate({ to: "/products/$productId", params: { productId: product.id } })
            }
          />
        }
      />
      <Input
        aria-label="Search products"
        placeholder="Search by name"
        icon={SearchLg}
        value={filters.search}
        onChange={setSearch}
        className="max-w-sm"
      />
      {renderList()}
    </>
  );

  function renderList() {
    if (isPending) return <RouteLoadingState label="Loading products" />;
    if (isError) return <LoadErrorState error={error} onRetry={() => void refetch()} />;
    if (page.items.length === 0) {
      return filters.search ? (
        <EmptyListState
          title="No products match"
          description={`Nothing is named like "${filters.search}".`}
        />
      ) : (
        <EmptyListState title="No products yet" description="Create the first one." />
      );
    }
    return (
      <div className="overflow-hidden rounded-xl ring-1 ring-secondary">
        <ProductsTable products={page.items} />
        <PaginationCardMinimal
          page={page.page}
          total={page.pageCount}
          pageSize={page.perPage}
          onPageChange={setPage}
          onPageSizeChange={(perPage) =>
            navigate({ search: (previous) => ({ ...previous, perPage, page: 1 }) })
          }
        />
      </div>
    );
  }
}
