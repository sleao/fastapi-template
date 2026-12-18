import { z } from "zod";

export const placeOrderFormSchema = z.object({
  productId: z.string().min(1, "Pick a product"),
  quantity: z
    .string()
    .trim()
    .regex(/^[1-9]\d*$/, "Enter a whole number from 1"),
});

export type PlaceOrderFormValues = z.infer<typeof placeOrderFormSchema>;

export const EMPTY_PLACE_ORDER_FORM: PlaceOrderFormValues = { productId: "", quantity: "1" };
