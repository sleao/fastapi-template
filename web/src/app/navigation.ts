import type { LinkProps } from "@tanstack/react-router";

interface NavigationItem {
  to: NonNullable<LinkProps["to"]>;
  label: string;
}

/** The app's sections: one per business module, in the header and on the home page. */
export const NAVIGATION: readonly NavigationItem[] = [
  // [new-module:nav]
];
