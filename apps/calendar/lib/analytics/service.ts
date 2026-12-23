/**
 * The one file that knows which analytics service this is (Beta3-D7, one module names the analytics service).
 * Changing service means changing this file; a test fails if the vendor is named anywhere else in the app.
 *
 * Read it in this order: `scriptProps`, what the script tag carries; `installBeforeSend`, which trims every payload
 * before it leaves the browser; and `track`, the only way the app sends an event.
 */
import type { EventData } from "./events";

const SCRIPT_URL = "https://cloud.umami.is/script.js";

// The script looks the hook up on `window` by this name.
const HOOK_NAME = "analyticsBeforeSend";

// The query parameters the app itself defines, and the three that say which campaign a visit came from. Anything
// else in an address (a click id, an email address someone pasted into a link) is never sent (Beta3-D9).
const KEPT_PARAMS = new Set([
  "venue",
  "artist",
  "month",
  "from",
  "sort",
  "utm_source",
  "utm_medium",
  "utm_campaign",
]);

declare global {
  interface Window {
    umami?: { track: (name: string, data: EventData) => unknown };
  }
}

/**
 * The script tag's attributes. Deliberately absent (Beta3-D9, Beta3-D13): `data-domains`, which matches exact
 * hostnames and would drop every metro but the one named; `data-do-not-track`, since everyone is counted; and any
 * `data-distinct-id` or salt setting, since visitors are counted the service's own way (Beta3-D2).
 */
export function scriptProps(siteId: string) {
  return {
    src: SCRIPT_URL,
    "data-website-id": siteId,
    "data-before-send": HOOK_NAME,
    // Core Web Vitals from real visits (Beta3-D3, real-visit vitals via the service).
    "data-performance": "true",
  };
}

// The script sends the page's address absolute, the referrer as a path after an in-app navigation, as a full
// address from another site, or "" for a direct visit. Each keeps its shape. The fragment is dropped with the rest.
function scrubAddress(value: string, origin: string, keep: Set<string>): string {
  if (value === "") return "";
  const url = new URL(value, origin);
  const query = new URLSearchParams([...url.searchParams].filter(([key]) => keep.has(key))).toString();
  const path = url.pathname + (query ? `?${query}` : "");
  // Rebuilt from the scheme and host, so a user name or password in an address is left behind. Not from
  // `url.origin`, which is the string "null" for an Android app's `android-app://` referrer.
  return value.startsWith("/") ? path : `${url.protocol}//${url.host}${path}`;
}

function scrub(payload: unknown, origin: string): Record<string, unknown> | null {
  if (typeof payload !== "object" || payload === null) return null;
  // `language` is left out: no requirement needs it. Everything else, the hostname included, goes as it came; the
  // hostname is the only thing that says which metro a visit was for (Beta3-D9).
  const rest = { ...(payload as Record<string, unknown>) };
  delete rest.language;
  if (typeof rest.url === "string") rest.url = scrubAddress(rest.url, origin, KEPT_PARAMS);
  if (typeof rest.referrer === "string") rest.referrer = scrubAddress(rest.referrer, origin, new Set());
  return rest;
}

/**
 * Puts the hook where the script looks for it. The script calls it outside its own `try`, so it never throws: a
 * payload that cannot be trimmed is dropped (null), rather than sent as it was (Beta3-D9).
 */
export function installBeforeSend(target: object): void {
  Object.assign(target, {
    [HOOK_NAME]: (_type: string, payload: unknown) => {
      try {
        return scrub(payload, (target as { location: { origin: string } }).location.origin);
      } catch {
        return null;
      }
    },
  });
}

/** Sends one event. Tracking must never break a page, so a missing, throwing or rejecting script is ignored. */
export function track(name: string, data: EventData): void {
  try {
    const result = window.umami?.track(name, data) as PromiseLike<unknown> | undefined;
    result?.then(undefined, () => {});
  } catch {
    // Deliberately silent.
  }
}
