import {
  EMPTY_PRODUCT_FORM,
  priceToCents,
  productFormSchema,
  toProductDraft,
} from "@/features/catalog/product.schema";

describe("priceToCents", () => {
  it("converts without floating point drift", () => {
    expect(priceToCents("0.29")).toBe(29);
    expect(priceToCents("19.99")).toBe(1999);
  });
});

describe("productFormSchema", () => {
  it("accepts a complete product", () => {
    const values = { ...EMPTY_PRODUCT_FORM, name: "Mug", sku: "MUG-1", price: "9.5" };

    expect(productFormSchema.safeParse(values).success).toBe(true);
  });

  it("rejects a price with more than two decimals", () => {
    const values = { ...EMPTY_PRODUCT_FORM, name: "Mug", sku: "MUG-1", price: "9.999" };

    expect(productFormSchema.safeParse(values).success).toBe(false);
  });
});

describe("toProductDraft", () => {
  it("turns a blank description into null", () => {
    const draft = toProductDraft({ name: " Mug ", sku: "MUG-1", price: "9.50", description: "  " });

    expect(draft).toEqual({ name: "Mug", sku: "MUG-1", priceCents: 950, description: null });
  });
});
