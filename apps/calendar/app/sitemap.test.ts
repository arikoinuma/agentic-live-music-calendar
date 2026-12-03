/**
 * The glue behind `/sitemap.xml` (GH-130, `GH-130-CR1-2`): which API answers become which URLs, when the API is not
 * called at all, and what happens when it fails.
 *
 * The policy itself is `lib/crawl-policy.test.ts`. Here the site's context and the three API getters are replaced, so
 * what is under test is only `app/sitemap.ts`. Expected URLs are literals: the ids are made different for each kind,
 * so a swap between the venue, artist and show answers shows up as a wrong URL.
 */

import { beforeEach, describe, expect, it, vi } from "vitest";
import { getArtists, getShows, getVenues } from "@/lib/api";
import { getSiteContext } from "@/lib/site-context";
import sitemap from "./sitemap";

vi.mock("@/lib/api", () => ({ getArtists: vi.fn(), getShows: vi.fn(), getVenues: vi.fn() }));
vi.mock("@/lib/site-context", () => ({ getSiteContext: vi.fn() }));

const PRODUCTION = { env: "prod" as const, slug: "msp", origin: "https://msp.example.com" };

beforeEach(() => {
  vi.resetAllMocks();
  vi.mocked(getSiteContext).mockResolvedValue(PRODUCTION);
  // Only the ids are read, so the answers carry nothing else; `as never` skips writing out the full API shapes.
  vi.mocked(getVenues).mockResolvedValue({ venues: [{ id: 1 }] } as never);
  vi.mocked(getArtists).mockResolvedValue({ artists: [{ id: 2 }] } as never);
  vi.mocked(getShows).mockResolvedValue({ shows: [{ id: 3 }] } as never);
});

describe("sitemap()", () => {
  it("puts each API answer under its own path, asking for shows with no query", async () => {
    // Proves (GH-130-D5): venues become /venue/, artists /artist/ and shows /show/, and shows come from the API's
    // default window (no query). Catches two envelopes swapped, which the type checker cannot see.
    expect((await sitemap()).map((entry) => entry.url)).toEqual([
      "https://msp.example.com/",
      "https://msp.example.com/venues",
      "https://msp.example.com/artists",
      "https://msp.example.com/venue/1",
      "https://msp.example.com/artist/2",
      "https://msp.example.com/show/3",
    ]);
    expect(getShows).toHaveBeenCalledExactlyOnceWith();
  });

  it.each([
    ["outside production", { env: "staging" as const, slug: "msp", origin: "https://msp.staging.example.com" }],
    ["with no zone", { env: "prod" as const, slug: "msp", origin: null }],
  ])("is empty %s and calls no API", async (_name, context) => {
    // Proves (GH-130-D2, GH-130-D3): when the answer is known to be empty the API is not asked, so a gated or
    // zone-less site cannot turn a crawler's request into three database reads.
    vi.mocked(getSiteContext).mockResolvedValue(context);

    expect(await sitemap()).toEqual([]);
    expect(getVenues).not.toHaveBeenCalled();
    expect(getArtists).not.toHaveBeenCalled();
    expect(getShows).not.toHaveBeenCalled();
  });

  it.each([
    ["venues", getVenues],
    ["artists", getArtists],
    ["shows", getShows],
  ])("fails when the %s call fails, instead of answering a shorter list", async (_name, getter) => {
    // Proves (GH-130-D6): an outage is an error (a 500 a crawler retries). Catches a well-meant try/catch that
    // returns [] or drops one kind, which would look to a crawler like pages being removed.
    vi.mocked(getter).mockRejectedValue(new Error("API down"));

    await expect(sitemap()).rejects.toThrow("API down");
  });
});
