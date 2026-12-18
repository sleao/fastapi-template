import { ProductStatusBadge } from "@/features/catalog/components/product-status-badge";
import type { Product } from "@/features/catalog/types";
import { Table } from "@/shared/components/ui/application/table/table";
import { formatCents } from "@/shared/utils/format";

/** The product list. A row opens the product. */
export function ProductsTable({ products }: { products: Product[] }) {
  return (
    <Table aria-label="Products">
      <Table.Header>
        <Table.Head id="name" label="Name" isRowHeader />
        <Table.Head id="sku" label="SKU" className="max-md:hidden" />
        <Table.Head id="status" label="Status" />
        <Table.Head id="price" label="Price" className="text-right" />
      </Table.Header>
      <Table.Body items={products}>
        {(product) => (
          <Table.Row id={product.id} href={`/products/${product.id}`}>
            <Table.Cell className="font-medium text-primary">{product.name}</Table.Cell>
            <Table.Cell className="whitespace-nowrap max-md:hidden">{product.sku}</Table.Cell>
            <Table.Cell>
              <ProductStatusBadge status={product.status} />
            </Table.Cell>
            <Table.Cell className="text-right whitespace-nowrap tabular-nums">
              {formatCents(product.priceCents)}
            </Table.Cell>
          </Table.Row>
        )}
      </Table.Body>
    </Table>
  );
}
