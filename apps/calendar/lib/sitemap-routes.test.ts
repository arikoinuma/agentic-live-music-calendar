/**
 * The guard that a new page cannot be added without deciding whether the sitemap lists it (GH-130-D7).
 *
 * Nothing else connects the two: `lib/crawl-policy.ts` holds its own list of paths, so a new `app/about/page.tsx`
 * would simply be missing from `sitemap.xml` and every other check would stay green. This file reads the page files
 * under `app/` from disk and requires each one to have a row in `PAGES` below, then checks that the sitemap agrees
 * with the row.
 *
 * Adding a page and seeing this fail? Add its row. `"listed"` also means adding its path in `sitemapEntries`;
 * anything else is the reason it is left out. `robots.txt` needs no change unless crawlers should be kept off it.
 *
 * Route handlers (`route.ts`) are not pages and are not scanned.
 */

import { readdirSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { describe, expect, it } from "vitest";
import { sitemapEntries } from "./crawl-policy";

/** Every page the app has, written by hand: `"listed"` in the sitemap, or the reason it is not. */
const PAGES: Record<string, "listed" | { leftOut: string }> = {
  "/": "listed",
  "/venues": "listed",
  "/artists": "listed",
  "/venue/[id]": "listed",
  "/artist/[id]": "listed",
  "/show/[id]": "listed",
  "/day/[date]": { leftOut: "repeats what the home page lists (GH-130-D5)" },
  "/gate": { leftOut: "the non-production password form; production disallows it (GH-130-D4)" },
  "/health": { leftOut: "diagnostics, so not advertised; still crawlable through the footer link" },
};

/**
 * The route of every `page.*` file under `app/`, as its folders spell it: `app/venue/[id]/page.tsx` is `/venue/[id]`.
 * A `(group)` folder and an `@slot` folder (a parallel route) do not appear in a URL, so they are dropped; a `_private`
 * folder is not routed at all.
 */
function pageRoutes(): string[] {
  const app = fileURLToPath(new URL("../app", import.meta.url));
  const routes = readdirSync(app, { recursive: true, encoding: "utf8" })
    .map((file) => file.split(/[\\/]/))
    .filter((parts) => /^page\.(tsx|ts|jsx|js)$/.test(parts[parts.length - 1]!))
    .map((parts) => parts.slice(0, -1))
    .filter((folders) => !folders.some((folder) => folder.startsWith("_")))
    .map((folders) => `/${folders.filter((folder) => !/^(\(.*\)$|@)/.test(folder)).join("/")}`)
    .sort();
  // A slot's page has its parent's URL, so one route can come from two files.
  return [...new Set(routes)];
}

/**
 * A pattern for the sitemap paths a route stands for: a dynamic segment matches any one segment, so `/venue/[id]`
 * matches `/venue/12` and `/day/[date]` matches `/day/2026-12-03`.
 */
function matcher(route: string): RegExp {
  return new RegExp(`^${route.replace(/\[[^\]]+\]/g, "[^/]+")}$`);
}

/** The paths the sitemap lists in production when the API has one venue, one artist and one show. */
const ORIGIN = "https://msp.example.com";
const listedPaths = sitemapEntries({
  env: "prod",
  origin: ORIGIN,
  venues: [{ id: 1 }],
  artists: [{ id: 2 }],
  shows: [{ id: 3 }],
}).map((entry) => entry.url.slice(ORIGIN.length));

describe("every page has a sitemap decision", () => {
  it("has exactly one row per page file under app/", () => {
    // Proves (GH-130-D7): a page added without a row fails here, and so does a row left behind by a removed page.
    expect(pageRoutes()).toEqual(Object.keys(PAGES).sort());
  });

  it.each(Object.entries(PAGES))("the sitemap agrees with the row for %s", (route, decision) => {
    // Proves (GH-130-D7): "listed" is true (the sitemap really has a path for it), and a left-out page really is not
    // listed. Catches a row marked "listed" whose path was never added to sitemapEntries.
    const matches = listedPaths.filter((path) => matcher(route).test(path));
    expect(matches.length > 0).toBe(decision === "listed");
  });

  it("matches a dynamic segment whatever it holds, a date as well as an id", () => {
    // Proves (GH-130-CR2-1): the row tests can see a day page in the sitemap. With a digits-only pattern they could
    // not, so "left out" went unchecked for /day/[date], and listing day pages correctly would still have failed.
    expect(matcher("/day/[date]").test("/day/2026-12-03")).toBe(true);
    expect(matcher("/venue/[id]").test("/venue/12")).toBe(true);
    expect(matcher("/venue/[id]").test("/venues")).toBe(false);
    expect(matcher("/venue/[id]").test("/venue/12/shows")).toBe(false);
  });

  it("lists nothing that is not a page marked listed", () => {
    // Proves (GH-130-D7): the sitemap names no path without a page behind it, for example one left after a rename.
    const listed = Object.keys(PAGES).filter((route) => PAGES[route] === "listed");
    expect(listedPaths.filter((path) => !listed.some((route) => matcher(route).test(path)))).toEqual([]);
  });
});
