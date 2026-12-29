/**
 * What an analytics event says (Beta3-D8, event is kind, page type, id).
 *
 * Read it in this order: `TRACK_NAMES`, the closed list of `data-track` values the app uses; `pageType`, the kind
 * of page a path is; and `toEvent`, which builds the event from a clicked element. Nothing here knows which service
 * receives it (that is service.ts).
 */

// Every `data-track` value in the app. A closed list, so a typo cannot silently split one count into two: the
// coverage test compares each attribute in `app/` with it. The names are what appears on the dashboard.
export const TRACK_NAMES = [
  "nav-home",
  "nav-venues",
  "nav-artists",
  "nav-status",
  "venue-link",
  "artist-link",
  "show-link",
  "day-link",
  "day-sort",
  "source-link",
  "map-link",
  "website-link",
  "venue-calendar-link",
  "phone-link",
  "email-link",
  "window-earlier",
  "window-later",
  "window-reset",
  "open-in-calendar",
  "venue-filter-input",
  "venue-filter-option",
  "venue-filter-remove",
  "artist-filter-input",
  "artist-filter-option",
  "artist-filter-remove",
  "month-filter-open",
  "month-filter-option",
  "clear-filters",
  "back-home",
  "error-retry",
  "gate-submit",
] as const;
export type TrackName = (typeof TRACK_NAMES)[number];

export type PageType =
  | "home"
  | "day"
  | "venue"
  | "venues"
  | "artist"
  | "artists"
  | "show"
  | "health"
  | "gate"
  | "other";

// A venue or artist is one label, "Zhora Darling (ID:3)": readable on the dashboard, with the id still in it, and one
// billed property rather than two (Beta3-D8, event is kind, page type, label).
export type EventData = { page: PageType; venue?: string; artist?: string };

// The only part of a DOM element an event is built from.
type Tracked = { getAttribute(name: string): string | null };

// The first path segment names the page. A `Map`, so a path such as `/constructor` cannot hit an object's own keys.
const PAGES = new Map<string, PageType>([
  ["", "home"],
  ["day", "day"],
  ["venue", "venue"],
  ["venues", "venues"],
  ["artist", "artist"],
  ["artists", "artists"],
  ["show", "show"],
  ["health", "health"],
  ["gate", "gate"],
]);

export function pageType(pathname: string): PageType {
  return PAGES.get(pathname.split("/")[1] ?? "") ?? "other";
}

/** An id attribute's value if it is a positive whole number, else null, so nothing else can ride along as an id. */
export function idOrNull(value: string | null): string | null {
  return value !== null && /^[1-9]\d*$/.test(value) ? value : null;
}

// The label for a venue or artist: nothing without a valid id, and the id alone if the name is missing.
function label(element: Tracked, kind: "venue" | "artist"): string | null {
  const id = idOrNull(element.getAttribute(`data-track-${kind}`));
  if (id === null) return null;
  const name = element.getAttribute(`data-track-${kind}-name`);
  return name ? `${name} (ID:${id})` : `ID:${id}`;
}

/**
 * The event for a clicked element, or null if it is not tracked (Beta3-K1, event built only from track attributes).
 *
 * Only the `data-track*` attributes and the page's TYPE are read. Anything else (text, an address, an input's value,
 * `dataset` in bulk) is how personal data would leak into a counts-only log (Req-ANL-4). Each property is also billed
 * as one more event, so nothing speculative goes in, and a missing id is left out rather than sent as 0.
 */
export function toEvent(
  element: Tracked,
  pathname: string,
): { name: string; data: EventData } | null {
  const name = element.getAttribute("data-track");
  if (!name) return null;
  const data: EventData = { page: pageType(pathname) };
  const venue = label(element, "venue");
  if (venue !== null) data.venue = venue;
  const artist = label(element, "artist");
  if (artist !== null) data.artist = artist;
  return { name, data };
}
