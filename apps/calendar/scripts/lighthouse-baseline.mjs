/**
 * The lab baseline of Core Web Vitals (Beta3-D12, lab baseline is a repeatable script).
 *
 *   LIGHTHOUSE_COMMIT=<sha served> node scripts/lighthouse-baseline.mjs https://msp.pebblebeats.com
 *
 * Measures five pages (home, the busiest day, the busiest venue, and one artist and one show from that venue),
 * five runs each, and appends the medians to docs/dev/performance-baseline.md. Staging is also behind Vercel's own
 * login, passed with VERCEL_AUTOMATION_BYPASS_SECRET. For a gated host, set
 * LIGHTHOUSE_GATE_PASSWORD: the script signs in through `/gate` in a fresh browser and points Lighthouse at that
 * browser, so the cookie stays on the site's own host. (Lighthouse's extra-headers option would send it to every
 * poster host too.) There is no interaction in a lab run, so Total Blocking Time stands where INP would.
 *
 * Read it in this order: the pure functions (tested), then `main`.
 */
import { execFile } from "node:child_process";
import { appendFile, mkdtemp, rm } from "node:fs/promises";
import { cpus, tmpdir } from "node:os";
import { join } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";
import { promisify } from "node:util";

export const LIGHTHOUSE = "lighthouse@13.9.1"; // pinned, so Drop B measures with the same tool
const RUNS = 5;
const PORT = 9333;
const RECORD = fileURLToPath(new URL("../../../docs/dev/performance-baseline.md", import.meta.url));
const AUDITS = { lcp: "largest-contentful-paint", cls: "cumulative-layout-shift", tbt: "total-blocking-time" };

export function median(values) {
  const sorted = [...values].sort((a, b) => a - b);
  const middle = Math.floor(sorted.length / 2);
  return sorted.length % 2 ? sorted[middle] : (sorted[middle - 1] + sorted[middle]) / 2;
}

/** One run's three numbers. A failed run throws: counted as zero it would look fast. */
export function metrics(report) {
  if (report.runtimeError) throw new Error(`Lighthouse failed: ${report.runtimeError.code}`);
  return Object.fromEntries(
    Object.entries(AUDITS).map(([name, id]) => {
      const value = report.audits?.[id]?.numericValue;
      if (typeof value !== "number") throw new Error(`Lighthouse report has no ${id}`);
      return [name, value];
    }),
  );
}

export function summarise(reports) {
  const runs = reports.map(metrics);
  return Object.fromEntries(Object.keys(AUDITS).map((name) => [name, median(runs.map((run) => run[name]))]));
}

/** The browser Lighthouse drove, which moves with Playwright's updates. */
export function browserOf(report) {
  return report.environment?.hostUserAgent?.match(/(?:Headless)?Chrome\/[\d.]+/)?.[0] ?? "unknown browser";
}

/** The key with the highest count; the earliest one on a tie. */
export function pickDay(counts) {
  return Object.keys(counts)
    .sort()
    .reduce((best, key) => (counts[key] > (counts[best] ?? -1) ? key : best), undefined);
}

/** Trades the Vercel bypass secret for a cookie on this host only. Without a secret there is nothing to do. */
export async function passVercelLogin(request, origin, secret) {
  if (!secret) return;
  await request.get(`${origin}/`, {
    headers: { "x-vercel-protection-bypass": secret, "x-vercel-set-bypass-cookie": "true" },
    maxRedirects: 0,
  });
}

// How many shows each date and each venue has on the home page, read from what a visitor sees.
async function choosePages(page, origin) {
  await page.goto(`${origin}/`, { waitUntil: "networkidle" });
  const { days, venues } = await page.evaluate(() => {
    const days = {};
    const venues = {};
    for (const row of document.querySelectorAll("main ol > li")) {
      const date = row.querySelector('h2 a[href^="/day/"]')?.getAttribute("href")?.slice("/day/".length);
      if (date) days[date] = row.querySelectorAll("article").length;
      for (const column of row.querySelectorAll("section")) {
        const href = column.querySelector('h3 a[href^="/venue/"]')?.getAttribute("href");
        if (href) venues[href] = (venues[href] ?? 0) + column.querySelectorAll("article").length;
      }
    }
    return { days, venues };
  });
  const day = pickDay(days);
  const venue = pickDay(venues);
  if (!day || !venue) throw new Error("No shows on the home page, so there is nothing to measure");

  await page.goto(`${origin}${venue}`, { waitUntil: "networkidle" });
  const first = (prefix) => page.locator(`main article a[href^="${prefix}"]`).first().getAttribute("href");
  const artist = await first("/artist/");
  const show = await first("/show/");
  return [
    { type: "home", path: "/", shows: Object.values(days).reduce((sum, count) => sum + count, 0) },
    { type: "day", path: `/day/${day}`, shows: days[day] },
    { type: "venue", path: venue, shows: venues[venue] },
    { type: "artist", path: artist, shows: null },
    { type: "show", path: show, shows: 1 },
  ];
}

async function run(url) {
  const { stdout } = await promisify(execFile)(
    "pnpm",
    ["dlx", LIGHTHOUSE, url, `--port=${PORT}`, "--output=json", "--quiet"],
    { maxBuffer: 64 * 1024 * 1024 },
  );
  const report = JSON.parse(stdout);
  // A redirect to the gate would measure the password form and call it the page.
  const final = new URL(report.finalDisplayedUrl);
  if (final.pathname === "/gate") throw new Error(`${url} was answered by the gate`);
  // The same for Vercel's login, which is on Vercel's own host.
  if (final.origin !== new URL(url).origin) throw new Error(`${url} ended up on ${final.origin}`);
  return report;
}

async function main(address) {
  const commit = process.env.LIGHTHOUSE_COMMIT;
  if (!address || !commit) {
    throw new Error("Usage: LIGHTHOUSE_COMMIT=<sha served> node scripts/lighthouse-baseline.mjs <site address>");
  }
  const origin = new URL(address).origin;
  const { chromium } = await import("@playwright/test");
  const profile = await mkdtemp(join(tmpdir(), "lighthouse-"));
  // A persistent context, because its cookies are the ones Lighthouse's own tab sees over the debugging port.
  const browser = await chromium.launchPersistentContext(profile, {
    executablePath: process.env.E2E_CHROMIUM_PATH || undefined,
    args: [`--remote-debugging-port=${PORT}`],
  });
  try {
    await passVercelLogin(browser.request, origin, process.env.VERCEL_AUTOMATION_BYPASS_SECRET);
    const page = await browser.newPage();
    const password = process.env.LIGHTHOUSE_GATE_PASSWORD;
    if (password) {
      await page.goto(`${origin}/gate`);
      await page.getByLabel("Password").fill(password);
      await page.getByRole("button", { name: "Continue" }).click();
      await page.waitForURL((url) => url.pathname !== "/gate/enter" && url.pathname !== "/gate");
    }

    const rows = [];
    let measuredWith = "unknown browser";
    for (const target of await choosePages(page, origin)) {
      const url = `${origin}${target.path}`;
      const reports = [];
      for (let i = 0; i < RUNS; i++) reports.push(await run(url));
      const result = summarise(reports);
      measuredWith = browserOf(reports[0]);
      rows.push(
        `| ${target.type} | ${url} | ${target.shows ?? "—"} | ${Math.round(result.lcp)} | ` +
          `${result.cls.toFixed(3)} | ${Math.round(result.tbt)} |`,
      );
      console.log(rows.at(-1));
    }

    await appendFile(
      RECORD,
      `\n## ${new Date().toISOString().slice(0, 10)}: ${origin}\n\n` +
        `Commit served: \`${commit}\`. Lighthouse ${LIGHTHOUSE.split("@")[1]}, mobile settings, ${measuredWith}, median of ${RUNS} runs. ` +
        `Machine: ${cpus()[0]?.model ?? "unknown"}.\n\n` +
        "| Page | Address | Shows | LCP (ms) | CLS | TBT (ms) |\n|---|---|---|---|---|---|\n" +
        rows.join("\n") +
        "\n",
    );
    console.log(`Recorded in ${RECORD}`);
  } finally {
    await browser.close();
    await rm(profile, { recursive: true, force: true });
  }
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  main(process.argv[2]).catch((error) => {
    console.error(error.message);
    process.exit(1);
  });
}
