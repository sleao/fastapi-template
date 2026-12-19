import { describe, expect, it } from "vitest";
import { NAVIGATION } from "@/app/navigation";
import { APP_NAME } from "@/shared/config/app";
import { renderRoute, screen, within } from "@/test/render";

describe("/", () => {
  it("shows the app's name", async () => {
    renderRoute("/");

    expect(await screen.findByRole("heading", { name: APP_NAME })).toBeInTheDocument();
  });

  it("links every section, or says how to add the first", async () => {
    renderRoute("/");
    const page = within(await screen.findByRole("main"));

    if (NAVIGATION.length === 0) {
      expect(page.getByText(/just new-module/)).toBeInTheDocument();
    }
    for (const item of NAVIGATION) {
      expect(page.getByRole("link", { name: item.label })).toHaveAttribute("href", item.to);
    }
  });
});
