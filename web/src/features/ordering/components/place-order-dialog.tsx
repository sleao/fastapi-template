import { useStore } from "@tanstack/react-form";
import { Plus } from "@untitledui/icons";
import { useState } from "react";
import { ProductSelect } from "@/features/catalog";
import { EMPTY_PLACE_ORDER_FORM, placeOrderFormSchema } from "@/features/ordering/order.schema";
import { usePlaceOrder } from "@/features/ordering/order.queries";
import {
  Dialog,
  DialogTrigger,
  Modal,
  ModalOverlay,
} from "@/shared/components/ui/application/modals/modal";
import { ErrorMessage } from "@/shared/components/error-message";
import { Button } from "@/shared/components/ui/base/buttons/button";
import { useAppForm } from "@/shared/form/form";

/**
 * "Place order": pick a product (the catalog's `ProductSelect`, through its
 * façade) and a quantity. The backend checks the product through the catalog's
 * façade too, and answers 409 if it was discontinued meanwhile.
 */
export function PlaceOrderDialog({ customerId }: { customerId: string }) {
  const [isOpen, setIsOpen] = useState(false);
  const { mutateAsync: placeOrder, error, reset } = usePlaceOrder();

  const form = useAppForm({
    defaultValues: EMPTY_PLACE_ORDER_FORM,
    validators: { onBlur: placeOrderFormSchema, onSubmit: placeOrderFormSchema },
    onSubmit: async ({ value, formApi }) => {
      await placeOrder({
        customerId,
        productId: value.productId,
        quantity: Number(value.quantity),
      });
      formApi.reset();
      setIsOpen(false);
    },
  });
  const productErrors = useStore(form.store, (state) => state.fieldMeta.productId?.errors ?? []);
  const isProductTouched = useStore(form.store, (state) => state.fieldMeta.productId?.isTouched);
  const productError = isProductTouched ? productErrors[0]?.message : undefined;

  return (
    <DialogTrigger
      isOpen={isOpen}
      onOpenChange={(nextIsOpen) => {
        setIsOpen(nextIsOpen);
        if (!nextIsOpen) reset();
      }}
    >
      <Button iconLeading={Plus}>Place order</Button>
      <ModalOverlay isDismissable>
        <Modal className="max-w-lg">
          <Dialog aria-label="Place order" className="flex flex-col gap-5 p-6">
            <h2 className="text-lg font-semibold text-primary">Place order</h2>
            <form
              className="flex flex-col gap-5"
              onSubmit={(event) => {
                event.preventDefault();
                void form.handleSubmit().catch(() => undefined);
              }}
            >
              <form.Field name="productId">
                {(field) => (
                  <ProductSelect
                    label="Product"
                    value={field.state.value || null}
                    onChange={(productId) => field.handleChange(productId ?? "")}
                    onBlur={field.handleBlur}
                    isInvalid={productError !== undefined}
                    hint={productError}
                  />
                )}
              </form.Field>
              <form.AppField name="quantity">
                {(field) => <field.TextField label="Quantity" inputMode="numeric" isRequired />}
              </form.AppField>
              <ErrorMessage error={error} />
              <div className="flex justify-end">
                <form.AppForm>
                  <form.SubmitButton>Place order</form.SubmitButton>
                </form.AppForm>
              </div>
            </form>
          </Dialog>
        </Modal>
      </ModalOverlay>
    </DialogTrigger>
  );
}
