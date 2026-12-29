/**
 * Beta3-T10: a real click in a real browser reaches the analytics service with the right name and ids.
 *
 * The service's script is never loaded (e2e/support/test.ts aborts outside requests), so `window.umami` is a
 * stand-in that reports each call to the test. It reports through `exposeBinding` because records kept on
 * `window` would be lost when a link leaves the page.
 *
 * Expected values are written from the plan's vocabulary and the sample data (venue 1 is The White Squirrel Bar,
 * venue 3 is Zhora Darling, the one with an address; artist 1 is Charlie Parr).
 */
import { expect, test } from "./support/test";
import type { Page } from "@playwright/test";

type Sent = { name: string; data: Record<string, string> };

// Collects what the app sends, from before its first script runs.
async function record(page: Page): Promise<Sent[]> {
  const sent: Sent[] = [];
  await page.exposeBinding("recordEvent", (_source, name: string, data: Record<string, string>) => {
    sent.push({ name, data });
  });
  await page.addInitScript(() => {
    const send = (window as unknown as { recordEvent: (name: string, data: unknown) => void }).recordEvent;
    Object.assign(window, { umami: { track: (name: string, data: unknown) => send(name, data) } });
  });
  return sent;
}

// The listener is attached when the page hydrates; the script tag is added by the same component's effect.
async function openReady(page: Page, path: string) {
  await page.goto(path);
  await expect(page.locator('script[data-website-id="e2e-site"]')).toBeAttached();
}

// Proves: a venue link records the venue it leads to.
test("a venue link records its venue", async ({ page }) => {
  const sent = await record(page);
  await openReady(page, "/");
  await page.getByRole("link", { name: "The White Squirrel Bar" }).first().click();
  await expect.poll(() => sent).toContainEqual({ name: "venue-link", data: { page: "home", venue: "The White Squirrel Bar (ID:1)" } });
});

// Proves (Beta3-U5): choosing an option with the keyboard emits a click, so it is counted.
test("an artist chosen with the keyboard records the artist", async ({ page }) => {
  const sent = await record(page);
  await openReady(page, "/");
  await page.getByLabel("Artists").fill("Charlie Parr");
  await expect(page.getByRole("option", { name: "Charlie Parr" })).toBeVisible();
  await page.keyboard.press("ArrowDown");
  await page.keyboard.press("Enter");
  await expect.poll(() => sent).toContainEqual({ name: "artist-filter-option", data: { page: "home", artist: "Charlie Parr (ID:1)" } });
});

// Proves: the month select, a different library component, is counted too.
test("a month chosen from the select is recorded", async ({ page }) => {
  const sent = await record(page);
  await openReady(page, "/");
  await page.getByLabel("Month").click();
  await page.getByRole("option", { name: "Next four weeks" }).click();
  await expect.poll(() => sent).toContainEqual({ name: "month-filter-option", data: { page: "home" } });
});

// Proves: a link that leaves the site is still recorded, with the venue and never the address itself.
test("an outside link records its kind and venue", async ({ page }) => {
  const sent = await record(page);
  await openReady(page, "/venue/3");
  await page.locator('a[data-track="map-link"]').click();
  await expect.poll(() => sent).toContainEqual({ name: "map-link", data: { page: "venue", venue: "Zhora Darling (ID:3)" } });
});

// Proves: a click on plain text is not an event.
test("a click on plain text records nothing", async ({ page }) => {
  const sent = await record(page);
  await openReady(page, "/");
  await page.getByRole("heading", { level: 1 }).click();
  // Then a tracked click, waited for, so "nothing before it" is not just "not arrived yet".
  await page.getByRole("link", { name: "Artists", exact: true }).click();
  await expect.poll(() => sent.map((event) => event.name)).toContain("nav-artists");
  expect(sent.map((event) => event.name)).toEqual(["nav-artists"]);
});

// Proves (Beta3-CR1-5): Enter in a field submits the form as ONE event, in a real browser.
test("Enter in the gate form records one submit", async ({ page }) => {
  const sent = await record(page);
  await openReady(page, "/gate");
  await page.getByLabel("Password").fill("anything");
  await page.getByLabel("Password").press("Enter");
  await expect.poll(() => sent).toContainEqual({ name: "gate-submit", data: { page: "gate" } });
  expect(sent).toHaveLength(1);
});
