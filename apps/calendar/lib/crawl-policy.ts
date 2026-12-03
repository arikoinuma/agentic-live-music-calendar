/**
 * The crawl policy: what `robots.txt` says and which URLs `sitemap.xml` lists (GH-130).
 *
 * Two pure functions, so the policy can be tested as a table without a server, the way `request-plan.ts` and
 * `site-url.ts` are. `app/robots.ts` and `app/sitemap.ts` are thin glue: they read the site's context
 * (`getSiteContext`) and, for the sitemap, the API's lists, and call these.
 *
 * Everything here follows one rule that the rest of the app already follows (C4-D7, C4-D8): crawling is welcome in
 * production and nowhere else, and the site's address comes from configuration (`SITE_ZONE`), never from a request.
 *
 *   production, zone set     robots allows all but the gate and status pages, and names `<origin>/sitemap.xml`; the sitemap
 *                            lists the index, venue, artist and show pages (shows in the API's default window), as
 *                            absolute URLs on the origin.
 *   production, no zone      the same robots rules with no `Sitemap:` line, and an empty sitemap: with no zone there is
 *                            no origin, so nothing is emitted rather than something wrong (C4-D8). Production is in
 *                            this state from the promotion that ships these routes until C11 Step 9(d) sets the zone.
 *   anything else            robots disallows everything and names no sitemap; the sitemap is empty. An unreadable
 *                            environment (`env` null) counts as "anything else", as it does everywhere (C4-PR1-16).
 *
 * `docs/dev/issues/gh-130-robots-and-sitemap.md`: GH-130-D2 (zone unset), GH-130-D3 (non-production),
 * GH-130-D4 (the gate page), GH-130-D5 (what the sitemap lists).
 */

import type { MetadataRoute } from "next";
import type { AppEnv } from "./app-env";
import { isNoindex } from "./site-url";

/** The slice of the site's context both functions read: where this is running and the site's own address (or null). */
type Where = { env: AppEnv | null; origin: string | null };

/**
 * What `robots.txt` says (GH-130-D2, GH-130-D3, GH-130-D4, GH-130-D8).
 *
 * Production allows everything except two pages. `/gate`: in production it is a "Password required" form that posts to
 * a 404, so there is nothing for a crawler to list (the page itself is `C4-CR1-2`). `/health`: the status page is
 * diagnostics for whoever runs the site (GH-130-D8). `Disallow` stops crawlers fetching a page; a search engine may
 * still list the bare address of one it finds linked. Any other environment disallows everything, beside the
 * `X-Robots-Tag` header the proxy already sends (C4-D7), and never names a sitemap.
 */
export function robotsPolicy({ env, origin }: Where): MetadataRoute.Robots {
  if (isNoindex(env)) return { rules: { userAgent: "*", disallow: "/" } };
  const rules = { userAgent: "*", allow: "/", disallow: ["/gate", "/health"] };
  // The Sitemap line is only written when there is an origin to build an absolute URL from (GH-130-D2).
  return origin === null ? { rules } : { rules, sitemap: `${origin}/sitemap.xml` };
}

/**
 * The URLs `sitemap.xml` lists (GH-130-D2, GH-130-D3, GH-130-D5): the three index pages, then each venue,
 * artist and show page in the order the API gave them. Day pages are left out: a day page repeats what the home
 * page already lists, while a venue, an artist and a show each have their own content and `schema.org` JSON-LD
 * (`arch-initial.md` §4).
 *
 * Empty outside production and with no origin. The caller checks `sitemapIsEmpty` first so it can skip the API calls
 * for an answer it already knows.
 */
export function sitemapEntries(
  input: Where & {
    venues: readonly { id: number }[];
    artists: readonly { id: number }[];
    shows: readonly { id: number }[];
  },
): MetadataRoute.Sitemap {
  const { origin } = input;
  if (sitemapIsEmpty(input) || origin === null) return [];
  // A new page is not picked up from here by itself: `sitemap-routes.test.ts` fails until it has a decision.
  const paths = [
    "/",
    "/venues",
    "/artists",
    ...input.venues.map((v) => `/venue/${v.id}`),
    ...input.artists.map((a) => `/artist/${a.id}`),
    ...input.shows.map((s) => `/show/${s.id}`),
  ];
  return paths.map((path) => ({ url: `${origin}${path}` }));
}

/**
 * Will the sitemap be empty whatever the API says? True outside production and with no origin
 * (GH-130-D2, GH-130-D3).
 */
export function sitemapIsEmpty({ env, origin }: Where): boolean {
  return isNoindex(env) || origin === null;
}
