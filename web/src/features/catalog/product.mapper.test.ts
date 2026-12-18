import type { ProductDto } from "@/features/catalog/product.dto";
import { toProduct, toUpdateProductPayload } from "@/features/catalog/product.mapper";

const productDto: ProductDto = {
  id: "7f1c0a52-3a43-4a8e-9a0f-1f4b2a1f9e10",
  name: "Espresso beans",
  sku: "BEAN-001",
  priceCents: 1890,
  status: "DISCONTINUED",
  description: null,
};

describe("toProduct", () => {
  it("maps the wire status to the domain status", () => {
    expect(toProduct(productDto).status).toBe("discontinued");
  });

  it("keeps a missing description as null", () => {
    expect(toProduct(productDto).description).toBeNull();
  });
});

describe("toUpdateProductPayload", () => {
  it("sends only the fields that changed", () => {
    expect(toUpdateProductPayload({ priceCents: 2000 })).toEqual({ priceCents: 2000 });
  });

  it("sends an explicit null to clear the description", () => {
    expect(toUpdateProductPayload({ description: null })).toEqual({ description: null });
  });
});
