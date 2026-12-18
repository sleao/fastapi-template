import { createFileRoute } from "@tanstack/react-router";
import {
  DiscontinueProductButton,
  EditProductForm,
  ProductStatusBadge,
  productQueryOptions,
  useProduct,
} from "@/features/catalog";
import { isNotFoundError } from "@/shared/api/api-error";
import { PageHeader } from "@/shared/components/page-header";
import {
  LoadErrorState,
  RouteLoadingState,
  RouteNotFoundState,
} from "@/shared/components/route-state";
import { Button } from "@/shared/components/ui/base/buttons/button";
import { formatCents } from "@/shared/utils/format";

export const Route = createFileRoute("/products/$productId")({
  loader: ({ context: { queryClient }, params }) =>
    queryClient.prefetchQuery(productQueryOptions(params.productId)),
  component: ProductPage,
});

function ProductPage() {
  const { productId } = Route.useParams();
  const { data: product, isPending, isError, error, refetch } = useProduct(productId);

  if (isPending) return <RouteLoadingState label="Loading product" />;
  if (isError) {
    // Tell "does not exist" from "failed to load": a 500 is not a missing product.
    return isNotFoundError(error) ? (
      <RouteNotFoundState title="Product not found" backHref="/products" backLabel="All products" />
    ) : (
      <LoadErrorState error={error} onRetry={() => void refetch()} />
    );
  }

  return (
    <>
      <PageHeader
        title={product.name}
        description={`${product.sku} · ${formatCents(product.priceCents)}`}
        actions={
          <>
            <Button color="secondary" href="/products">
              Back
            </Button>
            <DiscontinueProductButton product={product} />
          </>
        }
      />
      <div className="flex items-center gap-2">
        <ProductStatusBadge status={product.status} />
      </div>
      <section className="max-w-xl">
        {/* Keyed by id so navigating to another product starts a fresh form. */}
        <EditProductForm key={product.id} product={product} />
      </section>
    </>
  );
}
