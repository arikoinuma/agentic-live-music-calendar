/**
 * `/robots.txt`, from Next's metadata-route convention (GH-130).
 *
 * The policy is `lib/crawl-policy.ts`'s `robotsPolicy`; this file only asks where the site is running. It reads the
 * request's headers through `getSiteContext`, which makes the route dynamic: Next caches a `robots.ts` that uses no
 * request-time API at BUILD time, and a robots file built once would say the same thing in every environment and
 * for every zone. It makes no API call, so it stays up when the API is down.
 *
 * docs/dev/issues/gh-130-robots-and-sitemap.md: GH-130-D2, GH-130-D3, GH-130-D4.
 */

import type { MetadataRoute } from "next";
import { robotsPolicy } from "@/lib/crawl-policy";
import { getSiteContext } from "@/lib/site-context";

export default async function robots(): Promise<MetadataRoute.Robots> {
  const { env, origin } = await getSiteContext();
  return robotsPolicy({ env, origin });
}
