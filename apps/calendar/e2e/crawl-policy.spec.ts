/**
 * Journey J9 (GH-130): the real server serves `robots.txt` and `sitemap.xml`, and the local stack's say "stay out".
 *
 * The e2e stack is `APP_ENV=local` on `localhost:3100` with no `SITE_ZONE`, so it is a non-production host with no
 * origin. What the unit tests (`lib/crawl-policy.test.ts`) cannot show is that the two route files exist, are matched
 * by the proxy and answer as the right content types. What neither can show is a production build with a zone set
 * serving `msp.` URLs: that is C11 Step 9(e), read with `curl` on the real site.
 */
import { expect, test } from "./support/test";

test("robots.txt answers as plain text and disallows everything outside production", async ({ request }) => {
  // Proves (GH-130-D3): the route exists, is not swallowed by the proxy or a 404, is text/plain, and a local stack
  // tells crawlers to stay out without naming a sitemap (it has no origin to build one from).
  const response = await request.get("/robots.txt");

  expect(response.status()).toBe(200);
  expect(response.headers()["content-type"]).toContain("text/plain");
  const body = await response.text();
  expect(body).toContain("User-Agent: *");
  // The whole line, not a substring: production's "Disallow: /gate" contains "Disallow: /", and production with no zone
  // has no Sitemap line either, so anything looser cannot tell the two policies apart (GH-130-CR1-1).
  expect(body).toMatch(/^Disallow: \/$/m);
  expect(body).not.toContain("Allow:");
  expect(body).not.toContain("/gate");
  expect(body).not.toContain("Sitemap:");
});

test("sitemap.xml answers as XML and lists no URL outside production", async ({ request }) => {
  // Proves (GH-130-D2, GH-130-D3): the route exists and answers a valid, empty urlset, so a crawler told to read it
  // finds no URLs, and in particular no localhost ones.
  const response = await request.get("/sitemap.xml");

  expect(response.status()).toBe(200);
  expect(response.headers()["content-type"]).toContain("xml");
  const body = await response.text();
  expect(body).toContain("<urlset");
  expect(body).not.toContain("<loc>");
});
