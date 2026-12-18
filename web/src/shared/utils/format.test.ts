import { formatCents } from "@/shared/utils/format";

describe("formatCents", () => {
  it("writes cents as money with two decimals", () => {
    expect(formatCents(1250)).toBe("$12.50");
  });

  it("writes zero as a price, not as missing", () => {
    expect(formatCents(0)).toBe("$0.00");
  });
});
