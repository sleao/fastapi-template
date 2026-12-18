/**
 * A failed action, said where the user acted. Every mutation that can fail
 * shows its error through this, so a failure is never silent.
 */
export function ErrorMessage({ error }: { error: Error | null | undefined }) {
  if (!error) return null;
  return (
    <p role="alert" className="text-sm text-error-primary">
      {error.message}
    </p>
  );
}
