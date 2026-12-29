"use client";

// THE CALENDAR'S FILTER HEADER — a Client Component that holds no
// results. (The other is `ScrollRow`, which only scrolls a venue row on
// keyboard focus.)
//
// "Use client" is on this file because a combobox needs state and event
// handlers; nothing else about the calendar does except that one scroll
// handler, so the grid and the show blocks stay Server Components. The header never filters anything
// itself: a selection changes the URL, the server page re-renders from
// `searchParams` and streams new data down (arch-initial.md §4, "filter
// and view state: URL search params, not component state"). That is what
// makes a filtered calendar shareable and server-rendered.
//
// Everything it needs arrives as narrow, serialisable props built on the
// server — option lists, and month labels already formatted — so this
// file needs no Temporal and no API client. KEEP IT THAT WAY: import only
// from lib/calendar-href.ts (Temporal-free), never lib/params.ts or
// lib/dates.ts, or the ~36 KB gzipped polyfill ships to every visitor
// (the B3 plan's bundle check, Verification 3, catches it).
//
// No `useSearchParams`: it would need its own <Suspense> boundary, and the
// server has already parsed the URL and passes `filters` down.

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useOptimistic, useTransition } from "react";
import {
  Combobox,
  ComboboxChip,
  ComboboxChips,
  ComboboxChipsInput,
  ComboboxContent,
  ComboboxEmpty,
  ComboboxItem,
  ComboboxList,
  ComboboxValue,
  useComboboxAnchor,
} from "@repo/ui/components/combobox";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@repo/ui/components/select";
import type { TrackName } from "@/lib/analytics/events";
import {
  buildCalendarHref,
  hasActiveFilters,
  withIds,
  type CalendarFilters,
} from "@/lib/calendar-href";

type Option = { id: number; name: string };
type MonthOption = { value: string; label: string };

// What each picker's parts are called in analytics, and which id an option or chip carries. Typed against the closed
// list of names, so a misspelled one fails to compile.
const PICKER_TRACKING = {
  venue: {
    input: "venue-filter-input",
    option: "venue-filter-option",
    remove: "venue-filter-remove",
    idAttribute: "data-track-venue",
    nameAttribute: "data-track-venue-name",
  },
  artist: {
    input: "artist-filter-input",
    option: "artist-filter-option",
    remove: "artist-filter-remove",
    idAttribute: "data-track-artist",
    nameAttribute: "data-track-artist-name",
  },
} satisfies Record<string, Record<"input" | "option" | "remove", TrackName> & { idAttribute: string; nameAttribute: string }>;

// The select needs a real value for "no month filter" (the server's
// default four-week window); `null` isn't a selectable item.
const NEXT_FOUR_WEEKS = "next-four-weeks";

export function FilterHeader({
  filters,
  venues,
  artists,
  months,
}: {
  filters: CalendarFilters;
  venues: Option[];
  artists: Option[];
  months: MonthOption[];
}) {
  const router = useRouter();
  // `isPending` is true while the navigation below is in flight, which is
  // what lets the header say "Updating…" without any loading state of its
  // own. `useOptimistic` shows the new selection immediately and falls
  // back to the server's `filters` prop when the navigation lands.
  const [isPending, startTransition] = useTransition();
  const [current, setOptimistic] = useOptimistic(filters);

  function navigate(next: CalendarFilters) {
    // The Client Component never holds the calendar's results. A selection
    // changes the URL; the server page re-renders from `searchParams` and
    // streams new props down. `router.push` runs inside a transition, so
    // `isPending` says a navigation is in flight, and `useOptimistic` shows
    // the new selection at once, reverting to the server's value if the
    // navigation fails or lands elsewhere. `scroll: false` keeps the reader's
    // place instead of jumping to the top. Plan B3-D8: push, not replace, so
    // Back undoes a filter change.
    startTransition(() => {
      setOptimistic(next);
      router.push(buildCalendarHref(next), { scroll: false });
    });
  }

  const isFiltered = hasActiveFilters(current);

  return (
    <div
      aria-busy={isPending}
      className="mt-4 flex flex-col gap-3 md:flex-row md:items-end"
    >
      <div className="min-w-0 flex-1">
        <PickerLabel htmlFor="filter-venues">Venues</PickerLabel>
        <OptionPicker
          kind="venue"
          inputId="filter-venues"
          placeholder="Any venue"
          options={venues}
          selectedIds={current.venueIds}
          onChange={(ids) => navigate(withIds(current, "venueIds", ids))}
        />
      </div>
      <div className="min-w-0 flex-1">
        <PickerLabel htmlFor="filter-artists">Artists</PickerLabel>
        <OptionPicker
          kind="artist"
          inputId="filter-artists"
          placeholder="Any artist"
          options={artists}
          selectedIds={current.artistIds}
          onChange={(ids) => navigate(withIds(current, "artistIds", ids))}
        />
      </div>
      <div>
        <PickerLabel htmlFor="filter-month">Month</PickerLabel>
        <Select
          value={current.month ?? NEXT_FOUR_WEEKS}
          items={[{ value: NEXT_FOUR_WEEKS, label: "Next four weeks" }, ...months.map((m) => ({ value: m.value, label: m.label }))]}
          onValueChange={(value) =>
            navigate({ ...current, month: value === NEXT_FOUR_WEEKS ? null : value })
          }
        >
          <SelectTrigger id="filter-month" className="w-full md:w-48" data-track="month-filter-open">
            <SelectValue />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value={NEXT_FOUR_WEEKS} data-track="month-filter-option">Next four weeks</SelectItem>
            {months.map((m) => (
              <SelectItem key={m.value} value={m.value} data-track="month-filter-option">
                {m.label}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>
      </div>
      <div className="flex h-8 items-center gap-3 text-sm">
        {isFiltered && (
          // A plain link, not a handler: "clear" is just the URL with no
          // filters, so it works before hydration too.
          <Link href="/" className="underline" data-track="clear-filters">
            Clear filters
          </Link>
        )}
        <span role="status" className="text-muted-foreground">
          {isPending ? "Updating…" : ""}
        </span>
      </div>
    </div>
  );
}

function PickerLabel({ htmlFor, children }: { htmlFor: string; children: React.ReactNode }) {
  return (
    <label htmlFor={htmlFor} className="mb-1 block text-sm font-medium">
      {children}
    </label>
  );
}

// A multi-select with chips and type-to-filter (requirements: "multi-select
// list with ability to type and filter down the items"). Items are objects
// so the chip can show a name while the URL carries the id; Base UI needs
// to be told how to label one and how to tell two apart.
function OptionPicker({
  kind,
  inputId,
  placeholder,
  options,
  selectedIds,
  onChange,
}: {
  kind: keyof typeof PICKER_TRACKING;
  inputId: string;
  placeholder: string;
  options: Option[];
  selectedIds: number[];
  onChange: (ids: number[]) => void;
}) {
  const anchor = useComboboxAnchor();
  const selected = options.filter((o) => selectedIds.includes(o.id));
  const tracking = PICKER_TRACKING[kind];

  return (
    <Combobox
      multiple
      items={options}
      value={selected}
      itemToStringLabel={(o: Option) => o.name}
      isItemEqualToValue={(a: Option, b: Option) => a.id === b.id}
      onValueChange={(next: Option[]) => onChange(next.map((o) => o.id))}
    >
      <ComboboxChips ref={anchor}>
        <ComboboxValue>
          {(values: Option[]) => (
            <>
              {values.map((o) => (
                // `removeLabel` names the chip's icon-only remove button for
                // screen readers ("Remove Zhora Darling"); see B5-D3.
                <ComboboxChip
                  key={o.id}
                  removeLabel={`Remove ${o.name}`}
                  removeProps={{
                    "data-track": tracking.remove,
                    [tracking.idAttribute]: o.id,
                    [tracking.nameAttribute]: o.name,
                  }}
                >
                  {o.name}
                </ComboboxChip>
              ))}
              <ComboboxChipsInput
                id={inputId}
                data-track={tracking.input}
                placeholder={values.length > 0 ? "" : placeholder}
              />
            </>
          )}
        </ComboboxValue>
      </ComboboxChips>
      <ComboboxContent anchor={anchor}>
        <ComboboxEmpty>No matches</ComboboxEmpty>
        <ComboboxList>
          {(o: Option) => (
            <ComboboxItem
              key={o.id}
              value={o}
              data-track={tracking.option}
              {...{ [tracking.idAttribute]: o.id, [tracking.nameAttribute]: o.name }}
            >
              {o.name}
            </ComboboxItem>
          )}
        </ComboboxList>
      </ComboboxContent>
    </Combobox>
  );
}
