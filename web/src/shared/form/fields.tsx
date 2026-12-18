import { useStore } from "@tanstack/react-form";
import { Button } from "@/shared/components/ui/base/buttons/button";
import { Input } from "@/shared/components/ui/base/input/input";
import { TextArea } from "@/shared/components/ui/base/textarea/textarea";
import { useFieldContext, useFormContext } from "@/shared/form/form-context";

/**
 * The first validation message of the bound field, once the user has left it
 * (or tried to submit). Zod issues arrive as `{ message }` objects.
 */
function useFieldError(): string | undefined {
  const field = useFieldContext<unknown>();
  const errors = useStore(field.store, (state) => state.meta.errors);
  const isTouched = useStore(field.store, (state) => state.meta.isTouched);
  if (!isTouched || errors.length === 0) return undefined;
  const [firstError] = errors;
  if (typeof firstError === "string") return firstError;
  if (firstError && typeof firstError === "object" && "message" in firstError) {
    return String(firstError.message);
  }
  return undefined;
}

interface TextFieldProps {
  label: string;
  hint?: string;
  placeholder?: string;
  isRequired?: boolean;
  isDisabled?: boolean;
  /** "decimal" for amounts: a text input, so "12." survives while typing. */
  inputMode?: "text" | "decimal" | "numeric";
}

export function TextField({
  label,
  hint,
  placeholder,
  isRequired,
  isDisabled,
  inputMode,
}: TextFieldProps) {
  const field = useFieldContext<string>();
  const error = useFieldError();
  return (
    <Input
      label={label}
      name={field.name}
      value={field.state.value}
      onChange={field.handleChange}
      onBlur={field.handleBlur}
      placeholder={placeholder}
      isRequired={isRequired}
      isDisabled={isDisabled}
      inputMode={inputMode}
      isInvalid={error !== undefined}
      hint={error ?? hint}
    />
  );
}

interface TextAreaFieldProps {
  label: string;
  hint?: string;
  placeholder?: string;
  rows?: number;
}

export function TextAreaField({ label, hint, placeholder, rows = 4 }: TextAreaFieldProps) {
  const field = useFieldContext<string>();
  const error = useFieldError();
  return (
    <TextArea
      label={label}
      name={field.name}
      value={field.state.value}
      onChange={field.handleChange}
      onBlur={field.handleBlur}
      placeholder={placeholder}
      rows={rows}
      isInvalid={error !== undefined}
      hint={error ?? hint}
    />
  );
}

/** Submits the surrounding form; disabled while it can't, spinning while it does. */
export function SubmitButton({ children }: { children: string }) {
  const form = useFormContext();
  const [canSubmit, isSubmitting] = useStore(form.store, (state) => [
    state.canSubmit,
    state.isSubmitting,
  ]);
  return (
    <Button type="submit" isDisabled={!canSubmit} isLoading={isSubmitting}>
      {children}
    </Button>
  );
}
