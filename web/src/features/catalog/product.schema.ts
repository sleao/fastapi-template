import { z } from "zod";
import type { Product, ProductDraft } from "@/features/catalog/types";

/**
 * The product form: its Zod schema, its values, and the pure conversions
 * between form values (strings, as inputs hold them) and the domain.
 */

const PRICE_PATTERN = /^\d+(\.\d{1,2})?$/;

export const productFormSchema = z.object({
  name: z.string().trim().min(1, "Enter a name").max(255, "Keep it under 255 characters"),
  sku: z.string().trim().min(1, "Enter a SKU").max(64, "Keep it under 64 characters"),
  price: z.string().trim().regex(PRICE_PATTERN, "Enter a price like 12.50"),
  description: z.string().max(2000, "Keep it under 2000 characters"),
});

export type ProductFormValues = z.infer<typeof productFormSchema>;

export const EMPTY_PRODUCT_FORM: ProductFormValues = {
  name: "",
  sku: "",
  price: "",
  description: "",
};

/** "12.5" → 1250. Rounds, so binary floating point never costs a cent. */
export function priceToCents(price: string): number {
  return Math.round(Number(price) * 100);
}

export function centsToPrice(amountInCents: number): string {
  return (amountInCents / 100).toFixed(2);
}

export function toProductDraft(values: ProductFormValues): ProductDraft {
  const description = values.description.trim();
  return {
    name: values.name.trim(),
    sku: values.sku.trim(),
    priceCents: priceToCents(values.price),
    description: description === "" ? null : description,
  };
}

export function toProductFormValues(product: Product): ProductFormValues {
  return {
    name: product.name,
    sku: product.sku,
    price: centsToPrice(product.priceCents),
    description: product.description ?? "",
  };
}
