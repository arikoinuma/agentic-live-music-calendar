/**
 * T4 and T5: what leaves the browser is trimmed first (Beta3-D9), and tracking can never break a page.
 *
 * The service's script calls the before-send hook with each payload, so these tests call the installed hook the
 * same way, with payloads shaped like the ones its public source builds.
 */
import { afterEach, describe, expect, it, vi } from "vitest";
import { installBeforeSend, scriptProps, track } from "./service";

const ORIGIN = "https://msp.pebblebeats.com";

type Hook = (type: string, payload: unknown) => Record<string, unknown> | null;

// Installs the hook on a stand-in window and hands back the function the script would call, found by the name the
// script tag points at.
function installedHook(): Hook {
  const target: Record<string, unknown> = { location: { origin: ORIGIN } };
  installBeforeSend(target);
  return target[scriptProps("id")["data-before-send"]] as Hook;
}

const payload = (extra: Record<string, unknown>) => ({
  website: "id",
  hostname: "msp.pebblebeats.com",
  screen: "1x1",
  title: "Calendar",
  language: "en-US",
  url: `${ORIGIN}/`,
  referrer: "",
  ...extra,
});

afterEach(() => vi.unstubAllGlobals());

// --- T4: scrubbing --------------------------------------------------------------

describe("the before-send hook", () => {
  it("keeps only the query parameters the app defines", () => {
    // Proves: a click id or an email address in a link's query is not stored; the app's own filters are.
    const url = `${ORIGIN}/?venue=1&artist=2&month=2026-10&fbclid=abc&email=a%40b.com&utm_source=x#frag`;
    expect(installedHook()("event", payload({ url }))?.url).toBe(
      `${ORIGIN}/?venue=1&artist=2&month=2026-10&utm_source=x`,
    );
  });

  it("removes the referrer's query and keeps each referrer shape", () => {
    // Proves: a direct visit ("") and an in-app navigation (a path) both survive, and another site's query is gone.
    const hook = installedHook();
    expect(hook("event", payload({ referrer: "" }))?.referrer).toBe("");
    expect(hook("event", payload({ referrer: "/day/2026-10-07?sort=time" }))?.referrer).toBe("/day/2026-10-07");
    expect(hook("event", payload({ referrer: "https://example.com/search?q=me" }))?.referrer).toBe(
      "https://example.com/search",
    );
  });

  it("keeps an Android app's referrer readable", () => {
    // Proves (Beta3-CR1-1): Chrome on Android reports an app as `android-app://…`, whose URL origin is the string
    // "null". Sent that way, the source of the visit is lost for good.
    const referrer = "android-app://com.google.android.gm/?x=1";
    expect(installedHook()("event", payload({ referrer }))?.referrer).toBe("android-app://com.google.android.gm/");
  });

  it("drops the language, keeps the hostname, and adds no id", () => {
    // Proves: language is not needed by any requirement; the hostname is the only thing that says which metro a
    // visit was for (Beta3-D9); and visitors are counted the service's own way, with no id of ours (Beta3-D2).
    const sent = installedHook()("event", payload({}));
    expect(sent).not.toHaveProperty("language");
    expect(sent).not.toHaveProperty("id");
    expect(sent?.hostname).toBe("msp.pebblebeats.com");
  });

  it.each([null, "text", { url: "http://[" }])("drops an event it cannot scrub (%j), without throwing", (bad) => {
    // Proves: a failure sends nothing rather than sending it untrimmed, and never throws into the script.
    expect(installedHook()("event", bad)).toBeNull();
  });

  it("leaves the tag free to count every metro", () => {
    // Proves: no `data-domains`, which matches exact hostnames and would silently drop `msp.` (Beta3-D9). No
    // `data-do-not-track` either: everyone is counted (Beta3-D13).
    const props = scriptProps("site-1");
    expect(props["data-website-id"]).toBe("site-1");
    expect(props["data-performance"]).toBe("true");
    expect(props).not.toHaveProperty("data-domains");
    expect(props).not.toHaveProperty("data-do-not-track");
    expect(props).not.toHaveProperty("data-salt-rotation");
  });
});

// --- T5: tracking never breaks a page -------------------------------------------

describe("track", () => {
  it("hands the event to the service's script", () => {
    // Proves: the name and data arrive as given.
    const send = vi.fn();
    vi.stubGlobal("window", { umami: { track: send } });
    track("nav-home", { page: "home" });
    expect(send).toHaveBeenCalledWith("nav-home", { page: "home" });
  });

  it("does nothing when the script is not there", () => {
    // Proves: a blocked or not yet loaded script is not an error.
    vi.stubGlobal("window", {});
    expect(() => track("nav-home", { page: "home" })).not.toThrow();
  });

  it("swallows a script that throws or rejects", async () => {
    // Proves: neither a throw nor a rejected promise (which a `try` alone would miss) escapes.
    vi.stubGlobal("window", {
      umami: {
        track: () => {
          throw new Error("boom");
        },
      },
    });
    expect(() => track("nav-home", { page: "home" })).not.toThrow();

    const then = vi.fn();
    vi.stubGlobal("window", { umami: { track: () => ({ then }) } });
    track("nav-home", { page: "home" });
    expect(then).toHaveBeenCalledWith(undefined, expect.any(Function));
  });
});
