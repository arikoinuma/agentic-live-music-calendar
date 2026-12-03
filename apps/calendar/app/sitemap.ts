/**
 * `/sitemap.xml`, from Next's metadata-route convention (GH-130).
 *
 * `lib/crawl-policy.ts` decides what is listed; this file fetches what it needs. Where the answer is already known to
 * be empty (outside production, or no `SITE_ZONE` yet) it makes no API call at all. Otherwise it asks the API for the
 * venue and artist lists and for the shows in the API's default window (`getShows()` with no query: the weeks the home
 * page opens on). That is a choice, not every reachable show: later months (the home page's month menu) and each
 * artist's upcoming list link to shows past the window, and a crawler finds those by following links from the pages
 * listed here. The API has no cheap way to ask for all of them (`upcoming` without a venue or artist is refused with
 * a 422, api-contract.md §2), and past shows are left out on purpose.
 *
 * It does not catch an API failure (GH-130-D6): a crawler retries a 5xx, whereas a sitemap that silently dropped every
 * venue and show during an outage would look like a deliberate change. The `await` on `getSiteContext` reads the
 * request's headers, which keeps the route dynamic, so `next build` never calls the API.
 *
 * docs/dev/issues/gh-130-robots-and-sitemap.md: GH-130-D2, GH-130-D3, GH-130-D5, GH-130-D6.
 */

import type { MetadataRoute } from "next";
import { getArtists, getShows, getVenues } from "@/lib/api";
import { sitemapEntries, sitemapIsEmpty } from "@/lib/crawl-policy";
import { getSiteContext } from "@/lib/site-context";

export default async function sitemap(): Promise<MetadataRoute.Sitemap> {
  const { env, origin } = await getSiteContext();
  if (sitemapIsEmpty({ env, origin })) return [];

  const [venues, artists, shows] = await Promise.all([getVenues(), getArtists(), getShows()]);
  return sitemapEntries({ env, origin, venues: venues.venues, artists: artists.artists, shows: shows.shows });
}
