import { createFormHook } from "@tanstack/react-form";
import { SubmitButton, TextAreaField, TextField } from "@/shared/form/fields";
import { fieldContext, formContext } from "@/shared/form/form-context";

/**
 * Every form is built with `useAppForm` (TanStack Form + a Zod schema), never
 * with hand-rolled `useState`. Field components are bound by name:
 *
 *     <form.AppField name="name">{(field) => <field.TextField label="Name" />}</form.AppField>
 *
 * Add a field component here (and in fields.tsx) when a form needs a new kind.
 */
export const { useAppForm, withForm } = createFormHook({
  fieldContext,
  formContext,
  fieldComponents: { TextField, TextAreaField },
  formComponents: { SubmitButton },
});
