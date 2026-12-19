import { createFileRoute, Link } from "@tanstack/react-router";
import { NAVIGATION } from "@/app/navigation";
import { PageHeader } from "@/shared/components/page-header";
import { APP_DESCRIPTION, APP_NAME } from "@/shared/config/app";

export const Route = createFileRoute("/")({ component: HomePage });

/** The landing page: the app's sections, or how to add the first one. */
function HomePage() {
  return (
    <>
      <PageHeader title={APP_NAME} description={APP_DESCRIPTION} />
      {NAVIGATION.length === 0 ? (
        <p className="text-md text-tertiary">
          No modules yet. Add one with <code>just new-module &lt;module&gt; &lt;entity&gt;</code>;
          its pages appear here and in the header.
        </p>
      ) : (
        <ul className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {NAVIGATION.map((item) => (
            <li key={item.to}>
              <Link
                to={item.to}
                className="block rounded-xl border border-secondary p-5 text-lg font-semibold text-primary hover:bg-primary_hover"
              >
                {item.label}
              </Link>
            </li>
          ))}
        </ul>
      )}
    </>
  );
}
