import { useState } from "react";
import { useProducts } from "@/features/catalog/product.queries";
import { isOrderable } from "@/features/catalog/types";
import { Select } from "@/shared/components/ui/base/select/select";
import { formatCents } from "@/shared/utils/format";

const SEARCH_PAGE_SIZE = 20;

interface ProductSelectProps {
  label: string;
  value: string | null;
  onChange: (productId: string | null) => void;
  onBlur?: () => void;
  isInvalid?: boolean;
  hint?: string;
}

/**
 * Picks an orderable product, searching the catalog as the user types.
 * Exported through the catalog's façade, so another feature (ordering) can
 * offer the picker without knowing how products are fetched.
 */
export function ProductSelect({
  label,
  value,
  onChange,
  onBlur,
  isInvalid,
  hint,
}: ProductSelectProps) {
  const [search, setSearch] = useState("");
  const { data: page } = useProducts({ page: 1, perPage: SEARCH_PAGE_SIZE, search });
  const items = (page?.items ?? []).filter(isOrderable).map((product) => ({
    id: product.id,
    label: product.name,
    supportingText: formatCents(product.priceCents),
  }));

  return (
    <Select.ComboBox
      label={label}
      placeholder="Search products"
      items={items}
      inputValue={search}
      onInputChange={setSearch}
      selectedKey={value}
      onSelectionChange={(key) => onChange(key === null ? null : String(key))}
      onBlur={onBlur}
      isInvalid={isInvalid}
      hint={hint}
      shortcut={false}
    >
      {(item) => (
        <Select.Item id={item.id} supportingText={item.supportingText}>
          {item.label}
        </Select.Item>
      )}
    </Select.ComboBox>
  );
}
