/**
 * Beta3-T9: every control on every rendered screen is tracked (Beta3-D11, source scan plus rendered-page scan).
 *
 * The source scan (lib/analytics/coverage.test.ts) cannot see what a UI library renders, such as a chip's remove
 * button or a popup's options. This looks at the real page instead, with each popup open and a filter chosen.
 */
import { SCREENS } from "./support/screens";
import { expect, test } from "./support/test";
import type { Page } from "@playwright/test";

/** The visible controls with no `data-track`, and the venue or artist links whose id disagrees with their address. */
async function problems(page: Page) {
  return page.evaluate(() => {
    const controls = [
      ...document.querySelectorAll<HTMLElement>("a[href], button, form, input, [role=button], [role=option]"),
    ].filter(
      (element) =>
        element.getAttribute("aria-hidden") !== "true" &&
        !["hidden", "password"].includes(element.getAttribute("type") ?? "") &&
        // The popup library adds visually hidden "Dismiss" buttons for screen readers. They are inside the library,
        // not on screen, and take no attributes.
        !(element.tagName === "SPAN" && element.getAttribute("aria-label") === "Dismiss") &&
        element.getClientRects().length > 0,
    );
    const untracked = controls.filter((element) => !element.hasAttribute("data-track"));
    const wrongId = controls.filter((element) => {
      const [, kind, id] = element.getAttribute("href")?.match(/^\/(venue|artist)\/(\d+)/) ?? [];
      return kind !== undefined && element.getAttribute(`data-track-${kind}`) !== id;
    });
    // An id with no name would reach the dashboard as a bare number.
    const unnamed = controls.filter((element) =>
      ["venue", "artist"].some(
        (kind) => element.hasAttribute(`data-track-${kind}`) && !element.getAttribute(`data-track-${kind}-name`),
      ),
    );
    return {
      found: controls.length,
      unnamed: unnamed.map((element) => element.outerHTML.slice(0, 120)),
      untracked: untracked.map((element) => element.outerHTML.slice(0, 120)),
      wrongId: wrongId.map((element) => element.outerHTML.slice(0, 120)),
    };
  });
}

async function expectAllTracked(page: Page) {
  const result = await problems(page);
  // A scan that matched nothing would pass for the wrong reason. Every screen has at least the header's links.
  expect(result.found).toBeGreaterThan(0);
  expect(result.untracked).toEqual([]);
  expect(result.wrongId).toEqual([]);
  expect(result.unnamed).toEqual([]);
}

// Proves (Req-ANL-2): on each route and state, nothing clickable is missing its mark.
for (const screen of SCREENS) {
  test(`every control on ${screen.path} is tracked`, async ({ page }) => {
    await page.goto(screen.path);
    await screen.ready(page);
    await expectAllTracked(page);
  });
}

// Proves: the same for what only exists once a popup is open, with chips chosen so their remove buttons exist.
for (const label of ["Venues", "Artists", "Month"]) {
  test(`every control with the ${label} popup open is tracked`, async ({ page }) => {
    await page.goto("/?venue=1&artist=1");
    await expect(page.getByLabel(label)).toBeVisible();
    await page.getByLabel(label).click();
    await expect(page.getByRole("option").first()).toBeVisible();
    await expectAllTracked(page);
  });
}

// Proves (Beta3-CR1-2): on a venue's page every id is THAT venue's, on the links that lead elsewhere too (map,
// website, the venue's own calendar), which the link check above cannot judge. Venue 3 has all of them.
test("every venue id on a venue's page is that venue's", async ({ page }) => {
  await page.goto("/venue/3");
  await expect(page.locator('[data-track="map-link"]')).toBeVisible();
  await expectAllTracked(page);
  const ids = await page
    .locator("[data-track-venue]")
    .evaluateAll((elements) => elements.map((element) => element.getAttribute("data-track-venue")));
  expect(ids.length).toBeGreaterThan(1);
  expect(new Set(ids)).toEqual(new Set(["3"]));
});
