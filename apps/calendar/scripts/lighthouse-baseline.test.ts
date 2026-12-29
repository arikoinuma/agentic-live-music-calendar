/**
 * Beta3-T12: the arithmetic of the lab baseline (Beta3-D12, lab baseline is a repeatable script).
 *
 * The running of Lighthouse is not tested here (it needs a browser and a live site). These pin the numbers the
 * record is made of, with reports written by hand in the shape Lighthouse's JSON has.
 */
import { describe, expect, it, vi } from "vitest";
import { browserOf, median, metrics, passVercelLogin, pickDay, summarise } from "./lighthouse-baseline.mjs";

// A report with only the three audits the script reads.
const report = (lcp: number, cls: number, tbt: number) => ({
  audits: {
    "largest-contentful-paint": { numericValue: lcp },
    "cumulative-layout-shift": { numericValue: cls },
    "total-blocking-time": { numericValue: tbt },
  },
});

// --- the median -----------------------------------------------------------------

describe("the baseline's numbers", () => {
  it("takes the middle value of each metric across five runs", () => {
    // Proves: one slow run cannot move the number. The values are chosen so a mean would differ.
    const runs = [report(900, 0, 10), report(1000, 0.1, 20), report(1100, 0.02, 30), report(9000, 0.03, 40), report(950, 0.01, 500)];
    expect(summarise(runs)).toEqual({ lcp: 1000, cls: 0.02, tbt: 30 });
  });

  it("averages the middle two of an even count", () => {
    // Proves: the usual definition, so a different number of runs stays comparable.
    expect(median([4, 1, 3, 2])).toBe(2.5);
  });

  it.each([
    ["a run Lighthouse reports as failed", { runtimeError: { code: "NO_FCP" }, audits: {} }],
    ["a report with a missing metric", { audits: {} }],
  ])("refuses %s instead of counting it as zero", (_what, bad) => {
    // Proves: a failed run is an error. As a zero it would make the page look faster than it is.
    expect(() => metrics(bad)).toThrow();
  });

  it("names the browser that was measured", () => {
    // Proves (Beta3-CR1-8): a later run with a newer browser can be told apart from a change in the pages.
    expect(browserOf({ environment: { hostUserAgent: "Mozilla/5.0 HeadlessChrome/141.0.1.2 Safari/537.36" } })).toBe(
      "HeadlessChrome/141.0.1.2",
    );
    expect(browserOf({})).toBe("unknown browser");
  });

  it("picks the earliest of the days with the most shows", () => {
    // Proves: the same site gives the same choice of page.
    expect(pickDay({ "2026-10-09": 3, "2026-10-07": 5, "2026-10-08": 5 })).toBe("2026-10-07");
  });
});

// --- getting past Vercel's own login (staging) -------------------------------------

describe("passVercelLogin", () => {
  it("asks the site once for the bypass cookie, and does not follow a redirect with the secret", async () => {
    // Proves: the secret goes to the measured site only. A followed redirect could carry it to another host. The two
    // header names are Vercel's Protection Bypass for Automation (docs/dev/environments.md, "Releasing").
    const get = vi.fn();
    await passVercelLogin({ get }, "https://msp.staging.example", "s3cret");
    expect(get).toHaveBeenCalledExactlyOnceWith("https://msp.staging.example/", {
      headers: { "x-vercel-protection-bypass": "s3cret", "x-vercel-set-bypass-cookie": "true" },
      maxRedirects: 0,
    });
  });

  it("sends nothing when there is no secret", async () => {
    // Proves: production, which has no such login, is measured without an extra request.
    const get = vi.fn();
    await passVercelLogin({ get }, "https://msp.example", undefined);
    expect(get).not.toHaveBeenCalled();
  });
});
