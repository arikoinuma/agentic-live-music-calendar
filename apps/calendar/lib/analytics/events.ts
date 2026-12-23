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

// Strings, because the service stores properties as text and an id is a label here, never a quantity.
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

export function toEvent(
  // TODO(Ari): delete the two eslint comments with the gap; they only quiet "unused" while the body is a throw.
  // eslint-disable-next-line @typescript-eslint/no-unused-vars
  element: Tracked,
  // eslint-disable-next-line @typescript-eslint/no-unused-vars
  pathname: string,
): { name: string; data: EventData } | null {
  // TODO(Ari) — Key point of interest: an event is built ONLY from the data-track* attributes and the page's TYPE.
  //   Reading anything else (textContent, href, an input's value, dataset in bulk) is how personal data leaks into a
  //   counts-only log (Req-ANL-4, Beta3-D8). Each property is also billed as one more event, so nothing speculative
  //   goes in. (Beta3-K1)
  // To align: copy the Code lines by hand over the `throw` below, then run the Check.
  // Code:
  //   const name = element.getAttribute("data-track");
  //   if (!name) return null;
  //   const data: EventData = { page: pageType(pathname) };
  //   const venue = idOrNull(element.getAttribute("data-track-venue"));
  //   if (venue !== null) data.venue = venue;
  //   const artist = idOrNull(element.getAttribute("data-track-artist"));
  //   if (artist !== null) data.artist = artist;
  //   return { name, data };
  // Check: `pnpm --filter calendar exec vitest run lib/analytics/events` (T3), then `make e2e` for T10. The likeliest
  //   mistakes: `{ ...element.dataset }` (sends whatever is on the element), and `data.venue = Number(...)` for a
  //   missing attribute (sends 0).
  throw new Error("TODO(Ari)");
}
