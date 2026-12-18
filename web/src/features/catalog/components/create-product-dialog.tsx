import { Plus } from "@untitledui/icons";
import { useState } from "react";
import { ProductForm } from "@/features/catalog/components/product-form";
import { EMPTY_PRODUCT_FORM } from "@/features/catalog/product.schema";
import { useCreateProduct } from "@/features/catalog/product.queries";
import type { Product } from "@/features/catalog/types";
import {
  Dialog,
  DialogTrigger,
  Modal,
  ModalOverlay,
} from "@/shared/components/ui/application/modals/modal";
import { Button } from "@/shared/components/ui/base/buttons/button";

/** "New product": a button that opens the product form in a modal. */
export function CreateProductDialog({ onCreated }: { onCreated?: (product: Product) => void }) {
  const [isOpen, setIsOpen] = useState(false);
  const { mutateAsync: createProduct, error, reset } = useCreateProduct();

  return (
    <DialogTrigger
      isOpen={isOpen}
      onOpenChange={(nextIsOpen) => {
        setIsOpen(nextIsOpen);
        if (!nextIsOpen) reset();
      }}
    >
      <Button iconLeading={Plus}>New product</Button>
      <ModalOverlay isDismissable>
        <Modal className="max-w-lg">
          <Dialog aria-label="New product" className="flex flex-col gap-5 p-6">
            <h2 className="text-lg font-semibold text-primary">New product</h2>
            <ProductForm
              defaultValues={EMPTY_PRODUCT_FORM}
              submitLabel="Create product"
              isSkuEditable
              error={error}
              onSubmit={async (draft) => {
                const product = await createProduct(draft);
                setIsOpen(false);
                onCreated?.(product);
              }}
            />
          </Dialog>
        </Modal>
      </ModalOverlay>
    </DialogTrigger>
  );
}
