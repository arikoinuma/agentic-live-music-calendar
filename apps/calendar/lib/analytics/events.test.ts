/**
 * T2 and T3: the page type of a path, and the event built from a clicked element (Beta3-D8).
 *
 * Expected values are written from the plan's vocabulary and the app's routes.
 */
import { describe, expect, it } from "vitest";
import { pageType, toEvent } from "./events";

// A stand-in for a DOM element: `toEvent` only ever reads attributes, so this is all one needs to be.
const element = (attributes: Record<string, string>) => ({
  getAttribute: (name: string) => attributes[name] ?? null,
});

// --- T2: the page type ----------------------------------------------------------

describe("pageType", () => {
  it.each([
    ["/", "home"],
    ["/day/2026-10-07", "day"],
    ["/venue/3", "venue"],
    ["/venues", "venues"],
    ["/artist/1", "artist"],
    ["/artists", "artists"],
    ["/show/2", "show"],
    ["/health", "health"],
    ["/gate", "gate"],
    ["/nope", "other"],
  ])("calls %s a %s page", (path, type) => {
    // Proves: every route the app has is told apart, and `/venues` is not mistaken for a venue's page.
    expect(pageType(path)).toBe(type);
  });
});

// --- T3: the event (Beta3-K1) ---------------------------------------------------

describe("toEvent", () => {
  it("names the venue and artist, with their ids", () => {
    // Proves: the dashboard shows a readable name, and the id travels with it (Beta3-D8, "Name (ID:1)").
    const clicked = element({
      "data-track": "venue-link",
      "data-track-venue": "3",
      "data-track-venue-name": "Zhora Darling",
      "data-track-artist": "7",
      "data-track-artist-name": "Charlie Parr",
    });
    expect(toEvent(clicked, "/day/2026-10-07")).toEqual({
      name: "venue-link",
      data: { page: "day", venue: "Zhora Darling (ID:3)", artist: "Charlie Parr (ID:7)" },
    });
  });

  it("falls back to the id alone when there is no name", () => {
    // Proves: a forgotten or empty name still counts for the right venue.
    const clicked = element({ "data-track": "venue-link", "data-track-venue": "3", "data-track-venue-name": "" });
    expect(toEvent(clicked, "/")).toEqual({ name: "venue-link", data: { page: "home", venue: "ID:3" } });
  });

  it("leaves out a venue or artist whose id is missing or not a positive whole number", () => {
    // Proves: a name never stands without an id, and nothing else can ride along as one.
    const clicked = element({
      "data-track": "nav-home",
      "data-track-venue": "abc",
      "data-track-venue-name": "x",
      "data-track-artist-name": "y",
    });
    expect(toEvent(clicked, "/")).toEqual({ name: "nav-home", data: { page: "home" } });
  });

  it("reads nothing else from the element", () => {
    // Proves (Req-ANL-4): an address, typed text or any other attribute can never reach the service. `textContent`,
    // `href` and `value` are present on this element and must not appear.
    const clicked = {
      ...element({ "data-track": "email-link", href: "mailto:a@example.com", "data-other": "x" }),
      textContent: "a@example.com",
      href: "mailto:a@example.com",
      value: "typed",
    };
    expect(toEvent(clicked, "/venue/1")).toEqual({ name: "email-link", data: { page: "venue" } });
  });

  it("gives nothing for an element with no data-track", () => {
    // Proves: an untracked element produces no event at all.
    expect(toEvent(element({}), "/")).toBeNull();
  });
});
