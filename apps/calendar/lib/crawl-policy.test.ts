/**
 * The crawl policy: what `robots.txt` says and what `sitemap.xml` lists (GH-130).
 *
 * Both are pure functions of the environment, the site's origin and (for the sitemap) the API's lists, so they are
 * tested as tables with no server. Every expected value below is a literal written from the record's decisions
 * (`docs/dev/issues/gh-130-robots-and-sitemap.md`: GH-130-D2 the zone-unset state, GH-130-D3 non-production,
 * GH-130-D4 the gate page, GH-130-D5 the sitemap's contents), not read back from `crawl-policy.ts`, so a change
 * that broke a decision would turn a test red.
 * The real server, with the routes wired in, is `e2e/crawl-policy.spec.ts`.
 */

import { describe, expect, it } from "vitest";
import { robotsPolicy, sitemapEntries } from "./crawl-policy";

const ORIGIN = "https://msp.example.com";

describe("robotsPolicy", () => {
  it("allows production, keeps crawlers off the gate and status pages, and names the sitemap with an origin", () => {
    // Proves (GH-130-D4, GH-130-D8): production's exclusions are /gate (a dead form there) and /health (diagnostics),
    // and the sitemap line carries the origin built from configuration, so a crawler is told where the URL list is.
    expect(robotsPolicy({ env: "prod", origin: ORIGIN })).toEqual({
      rules: { userAgent: "*", allow: "/", disallow: ["/gate", "/health"] },
      sitemap: "https://msp.example.com/sitemap.xml",
    });
  });

  it("still serves production's policy with no Sitemap line when no zone is configured", () => {
    // Proves (GH-130-D2, C4-D8): production runs without SITE_ZONE until C11 Step 9(d). With no zone there is no
    // origin, so the file names no sitemap rather than a wrong address, and the rules themselves do not change.
    const policy = robotsPolicy({ env: "prod", origin: null });
    expect(policy.rules).toEqual({ userAgent: "*", allow: "/", disallow: ["/gate", "/health"] });
    expect("sitemap" in policy).toBe(false);
  });

  it.each(["staging", "dev", "local", null] as const)("disallows everything for %s and names no sitemap", (env) => {
    // Proves (GH-130-D3, C4-D7): every environment but production, and an unreadable one, tells crawlers to stay out
    // beside the X-Robots-Tag header, and never advertises a sitemap, even when an origin exists (staging has one).
    const policy = robotsPolicy({ env, origin: "https://msp.staging.example.com" });
    expect(policy.rules).toEqual({ userAgent: "*", disallow: "/" });
    expect("sitemap" in policy).toBe(false);
  });
});

describe("sitemapEntries", () => {
  // The API's lists, reduced to the ids the sitemap reads. Written by hand so the expected URLs below are too.
  const venues = [{ id: 3 }, { id: 1 }];
  const artists = [{ id: 20 }, { id: 7 }];
  const shows = [{ id: 41 }, { id: 9 }];

  it("lists the index pages, then each venue, artist and show, as absolute URLs on the origin", () => {
    // Proves (GH-130-D5): the three index pages first, then the detail pages that carry their own content and JSON-LD,
    // in the order the API gave them; every URL is `<origin><path>` and nothing else (no day pages, no query strings).
    expect(sitemapEntries({ env: "prod", origin: ORIGIN, venues, artists, shows }).map((e) => e.url)).toEqual([
      "https://msp.example.com/",
      "https://msp.example.com/venues",
      "https://msp.example.com/artists",
      "https://msp.example.com/venue/3",
      "https://msp.example.com/venue/1",
      "https://msp.example.com/artist/20",
      "https://msp.example.com/artist/7",
      "https://msp.example.com/show/41",
      "https://msp.example.com/show/9",
    ]);
  });

  it("lists only the index pages when the API returned nothing", () => {
    // Proves (GH-130-D5): an empty calendar still has three real pages, and an empty list does not throw.
    const entries = sitemapEntries({ env: "prod", origin: ORIGIN, venues: [], artists: [], shows: [] });
    expect(entries.map((e) => e.url)).toEqual([
      "https://msp.example.com/",
      "https://msp.example.com/venues",
      "https://msp.example.com/artists",
    ]);
  });

  it("is empty when no zone is configured", () => {
    // Proves (GH-130-D2, C4-D8): no origin means no absolute URL, so the sitemap is empty, not relative or wrong.
    expect(sitemapEntries({ env: "prod", origin: null, venues, artists, shows })).toEqual([]);
  });

  it.each(["staging", "dev", "local", null] as const)("is empty for %s even with an origin", (env) => {
    // Proves (GH-130-D3): a non-production sitemap would advertise URLs that sit behind the password gate, and an
    // unreadable environment is treated as non-production (C4-PR1-16).
    expect(sitemapEntries({ env, origin: "https://msp.staging.example.com", venues, artists, shows })).toEqual([]);
  });
});
