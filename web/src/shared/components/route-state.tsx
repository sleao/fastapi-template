import { AlertCircle, SearchLg } from "@untitledui/icons";
import type { ReactNode } from "react";
import { EmptyState } from "@/shared/components/ui/application/empty-state/empty-state";
import { LoadingIndicator } from "@/shared/components/ui/application/loading-indicator/loading-indicator";
import { Button } from "@/shared/components/ui/base/buttons/button";
import { isApiError } from "@/shared/api/api-error";

/**
 * What a route renders when it has no data to show. A route never returns
 * `null`: still loading, not found, failed and empty look the same blank page
 * to the user, so each gets its own state (docs/frontend.md, "Route states").
 */

export function RouteLoadingState({ label }: { label: string }) {
  return (
    <div className="flex min-h-64 items-center justify-center">
      <LoadingIndicator type="line-spinner" size="md" label={label} />
    </div>
  );
}

interface StateProps {
  title: string;
  description?: string;
  action?: ReactNode;
}

function CenteredState({
  title,
  description,
  action,
  icon,
}: StateProps & { icon: typeof SearchLg }) {
  return (
    <EmptyState size="md">
      <EmptyState.Header>
        <EmptyState.FeaturedIcon icon={icon} color="gray" />
      </EmptyState.Header>
      <EmptyState.Content>
        <EmptyState.Title>{title}</EmptyState.Title>
        {description && <EmptyState.Description>{description}</EmptyState.Description>}
      </EmptyState.Content>
      {action && <EmptyState.Footer>{action}</EmptyState.Footer>}
    </EmptyState>
  );
}

/** The route points at an id that is not one (a 404). Give a way back. */
export function RouteNotFoundState({
  title,
  backHref,
  backLabel,
}: {
  title: string;
  backHref: string;
  backLabel: string;
}) {
  return (
    <CenteredState
      icon={SearchLg}
      title={title}
      description="It may have been removed, or the link is wrong."
      action={
        <Button color="secondary" href={backHref}>
          {backLabel}
        </Button>
      }
    />
  );
}

/** Loading failed for any other reason. Say what happened and offer a retry. */
export function LoadErrorState({ error, onRetry }: { error: unknown; onRetry: () => void }) {
  const detail = isApiError(error) ? error.detail : "Check your connection and try again.";
  return (
    <CenteredState
      icon={AlertCircle}
      title="Couldn't load this"
      description={detail}
      action={
        <Button color="secondary" onClick={onRetry}>
          Try again
        </Button>
      }
    />
  );
}

/** The list is genuinely empty (or nothing matches the filters). */
export function EmptyListState(props: StateProps) {
  return <CenteredState icon={SearchLg} {...props} />;
}
