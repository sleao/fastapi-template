import {
  productFormSchema,
  toProductDraft,
  type ProductFormValues,
} from "@/features/catalog/product.schema";
import type { ProductDraft } from "@/features/catalog/types";
import { ErrorMessage } from "@/shared/components/error-message";
import { useAppForm } from "@/shared/form/form";

interface ProductFormProps {
  defaultValues: ProductFormValues;
  submitLabel: string;
  /** The SKU identifies a product; it is set once, at creation. */
  isSkuEditable: boolean;
  /** Saves the draft; a rejection keeps the form as the user left it. */
  onSubmit: (draft: ProductDraft) => Promise<unknown>;
  /** The last save's failure, written under the fields. */
  error?: Error | null;
}

export function ProductForm({
  defaultValues,
  submitLabel,
  isSkuEditable,
  onSubmit,
  error,
}: ProductFormProps) {
  const form = useAppForm({
    defaultValues,
    validators: { onBlur: productFormSchema, onSubmit: productFormSchema },
    onSubmit: async ({ value, formApi }) => {
      await onSubmit(toProductDraft(value));
      // Re-baseline, so the saved values are the new "clean" state.
      formApi.reset(value);
    },
  });

  return (
    <form
      className="flex flex-col gap-5"
      onSubmit={(event) => {
        event.preventDefault();
        void form.handleSubmit().catch(() => undefined);
      }}
    >
      <form.AppField name="name">
        {(field) => <field.TextField label="Name" isRequired />}
      </form.AppField>
      <form.AppField name="sku">
        {(field) => (
          <field.TextField
            label="SKU"
            isRequired
            isDisabled={!isSkuEditable}
            hint={isSkuEditable ? undefined : "A product's SKU can't change."}
          />
        )}
      </form.AppField>
      <form.AppField name="price">
        {(field) => (
          <field.TextField label="Price" inputMode="decimal" placeholder="0.00" isRequired />
        )}
      </form.AppField>
      <form.AppField name="description">
        {(field) => <field.TextAreaField label="Description" />}
      </form.AppField>
      <ErrorMessage error={error} />
      <div className="flex justify-end">
        <form.AppForm>
          <form.SubmitButton>{submitLabel}</form.SubmitButton>
        </form.AppForm>
      </div>
    </form>
  );
}
