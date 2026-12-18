import { Link } from "@tanstack/react-router";
import type { ReactNode } from "react";

const NAVIGATION = [
  { to: "/products", label: "Products" },
  { to: "/orders", label: "Orders" },
  // [new-module:nav]
] as const;

/** The frame around every page: top navigation and a centred content column. */
export function AppShell({ children }: { children: ReactNode }) {
  return (
    <div className="min-h-dvh bg-primary">
      <header className="border-b border-secondary">
        <nav className="mx-auto flex h-16 max-w-6xl items-center gap-8 px-4 md:px-8">
          <span className="text-md font-semibold text-primary">App</span>
          <ul className="flex gap-1">
            {NAVIGATION.map((item) => (
              <li key={item.to}>
                <Link
                  to={item.to}
                  className="rounded-md px-3 py-2 text-sm font-semibold text-quaternary hover:bg-primary_hover hover:text-secondary"
                  activeProps={{ className: "bg-active text-secondary" }}
                >
                  {item.label}
                </Link>
              </li>
            ))}
          </ul>
        </nav>
      </header>
      <main className="mx-auto flex max-w-6xl flex-col gap-6 px-4 py-8 md:px-8">{children}</main>
    </div>
  );
}
