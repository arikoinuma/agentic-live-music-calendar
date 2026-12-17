# Agentic Live Music Calendar — Data Model

**Status:** Implemented — the schema is built and migrated (A1, `docs/dev/implementations/alpha/a1-data-layer.md`); the models in `apps/api/app/db/` win where the two differ
**Date:** August 14, 2026
**Purpose:** Canonical Postgres schema for the application, derived from `requirements-initial.md` (screen-by-screen functional requirements), `arch-initial.md` Section 6 (data architecture) and Section 7 (agent workflow and auditability), and `project-overview.md` (problem statement). This document assumes familiarity with all three.

This covers the **Postgres schema only** — the canonical, validated store. Raw agent-extraction output before validation lives in MongoDB as schema-flexible documents (see `arch-initial.md` Section 6); that shape is deliberately not fixed here, since the entire point of staging it in Mongo is that it varies by venue and hasn't been normalized yet. Page snapshots live in R2 as blobs, referenced by key.

---

## 1. Conventions

- **Primary keys:** `id`, `Integer`, autoincrementing — consistent with the first migration (`db2aedec0bb9_create_metro_and_venue_tables.py`), which already establishes this for `metro` and `venue`.
- **Table names:** singular, `snake_case` (`venue`, not `venues`).
- **Timestamps:** `created_at` / `updated_at`, `timestamptz`, defaulting to `now()`, on every table below unless noted otherwise.
- **Enums:** implemented as native Postgres `ENUM` types, not free-text columns, for the fields `arch-initial.md` Section 6 calls out as "single-valued, stable dimensions" (age restriction, venue type, setting, seating, etc.) — typed for reliable indexed filtering.
- **Shared vocabulary, multi-valued:** genre and instrument are "multi-valued dimensions... many-to-many join tables against a shared vocabulary that contributors can extend" per the same section. Each gets its own lookup table plus a join table.
- **`extra_metadata` JSONB:** present on `venue` and `artist` per the metadata schema in Section 6 — speculative or newly-requested fields land here first, filterable via a GIN index, and graduate to a real typed column once they prove out.
- **Soft delete:** used only where the product spec calls for it explicitly. That's `show.status`, per the reconciliation rule in `requirements-initial.md` ("marked removed, not deleted outright — the record and its history are kept"). Venue and Artist edits don't need a status column — they're "cheap and instantly revertable" through the audit trail's previous/new value pairs instead (`arch-initial.md` Section 7).
- **Metro scoping:** `venue` and `show` (transitively, via venue) carry `metro_id`. `artist` and the vocabulary tables (`genre`, `instrument`) are global, since artists and shared vocabulary aren't metro-specific (`arch-initial.md` Section 1). Enforcement of this split in application code is tracked as a deferred item in `arch-initial.md` Section 11, not built yet.

---

## 2. Core calendar domain

```mermaid
erDiagram
    METRO ||--o{ VENUE : scopes
    VENUE ||--o{ SHOW : hosts
    VENUE ||--o{ VENUE_SOCIAL : has
    EVENT ||--o{ SHOW : groups
    SHOW ||--o{ SHOW_ARTIST : lineup
    ARTIST ||--o{ SHOW_ARTIST : performs_in
    ARTIST ||--o{ ARTIST_SOCIAL : has
    ARTIST ||--o{ ARTIST_GENRE : tagged
    GENRE ||--o{ ARTIST_GENRE : tags
    ARTIST ||--o{ ARTIST_INSTRUMENTATION : plays
    INSTRUMENT ||--o{ ARTIST_INSTRUMENTATION : used_by
    ARTIST ||--o{ ARTIST_MEMBER : has
    MEMBER ||--o{ ARTIST_MEMBER : belongs_to
```

### `metro`

Already established by the first migration. Listed here for completeness.

| Column | Type | Nullable | Notes |
|---|---|---|---|
| `id` | Integer | PK | |
| `name` | String | No | |
| `slug` | String | No | Added by C4 ([C4-D3: metro slug column rules]). The metro's short code in its web address: `msp` in `msp.<domain>` (`alpha-deployment-plan.md` [Dep-D2: One domain, with a host per environment], [Dep-D3: Three-letter metro slugs]). Unique (`metro_slug_key`), and a CHECK (`metro_slug_format_check`) limits it to 3 to 32 characters, a letter first, lowercase letters, digits and hyphens, not ending in a hyphen. The reserved words that can never be a slug (`www`, `api`, `staging`, ...) are a rule about addressing, kept in `apps/calendar/lib/reserved-slugs.json` and checked against the seed by a test. |
| `timezone` | String | No | IANA name, e.g. `America/Chicago`. Drives the per-metro 4 a.m. agent trigger (`arch-initial.md` Section 11). It is also the zone every `show.date` / `start_time` / `end_time` (and `show_artist.start_time`) in the metro is read in: those columns are naive, local wall-clock values, and an extraction source that gives an offset or UTC (schema.org JSON-LD does) is converted into this zone before it is stored (`requirements-initial.md`, Metro). |

### `venue`

Required fields per `requirements-initial.md` are marked `*`: **Venue name**, **Live Music Calendar URL**.

| Column | Type | Nullable | Notes |
|---|---|---|---|
| `id` | Integer | PK | |
| `metro_id` | Integer, FK → `metro.id` | No | |
| `name` | String | No | * |
| `calendar_url` | String | No | * "Live Music Calendar URL" |
| `photo_url` | String | Yes | Link to a photo hosted elsewhere. |
| `address` | Text | Yes | Rendered as a constructed Google Maps search link, no geocoding (`arch-initial.md` Section 4). |
| `phone_numbers` | `text[]` | Yes | Venue can list more than one; a plain array rather than a child table since entries carry no per-entry metadata. |
| `emails` | `text[]` | Yes | Same reasoning as `phone_numbers`. |
| `website` | String | Yes | |
| `age_restriction` | Enum `age_restriction` (`all_ages`, `twenty_one_plus`) | Yes | Venue-level default; a `show` can override. |
| `serves_alcohol` | Boolean | Yes | Venue-level default; a `show` can override. |
| `venue_type` | Enum `venue_type` (`bar`, `club`, `theater`, `coffeehouse`, `arena`, `park`, `other`) | Yes | Single-valued, stable dimension → typed column, not a vocab table (`arch-initial.md` Section 6). |
| `setting` | Enum `setting` (`indoor`, `outdoor`, `both`) | Yes | Venue-level default; a `show` can override. |
| `seating` | Enum `seating` (`standing`, `seated`, `both`) | Yes | Venue-level default; a `show` can override. |
| `fetch_strategy` | Enum `fetch_strategy` (`http`, `browser`) | No, default `http` | "Fetch strategy remains configurable per venue" (`arch-initial.md` Section 7) — set to `browser` when a venue's calendar needs Playwright (click-driven "load more"). |
| `extra_metadata` | JSONB | Yes | GIN-indexed; speculative fields land here before graduating to a column. |

### `venue_social`

"A venue can associate many social accounts... a 'type' of Social, which specifies whether it's Instagram, YouTube, TikTok, etc." One row per account.

| Column | Type | Nullable | Notes |
|---|---|---|---|
| `id` | Integer | PK | |
| `venue_id` | Integer, FK → `venue.id` | No | |
| `platform` | Enum `social_platform` (`instagram`, `youtube`, `tiktok`, `facebook`, `x`, `spotify`, `bandcamp`, `soundcloud`, `other`) | No | |
| `url` | String | No | |
| `label` | String | Yes | Free-text platform name when `platform = 'other'`. |

### `artist`

Required field: **Artist name**.

| Column | Type | Nullable | Notes |
|---|---|---|---|
| `id` | Integer | PK | Global, not metro-scoped — artists tour between markets. |
| `name` | String | No | * |
| `photo_url` | String | Yes | |
| `website` | String | Yes | |
| `hometown` | Text | Yes | Free text, not an FK to `metro` — "not a reference to a particular metro, even though the concept is similar." |
| `format` | Enum `artist_format` (`solo`, `duo`, `trio`, `band`) | Yes | Describes the act itself, not a given performance's configuration (a solo artist with a backing band is still `solo`). |
| `repertoire` | Enum `artist_repertoire` (`original`, `cover`, `both_other`) | Yes | Fixed enum, explicitly not a tag set per the spec. |
| `extra_metadata` | JSONB | Yes | GIN-indexed, same pattern as `venue.extra_metadata`. |

Note: an agent-created stub state for artists (name-only records awaiting enrichment) is called out in `requirements-initial.md` as a *possible* v2 feature, not a v1 requirement — no column added for it yet. See [Section 5](#5-open-questions--deferred).

### `artist_social`

Same shape as `venue_social`, scoped to artist instead.

| Column | Type | Nullable | Notes |
|---|---|---|---|
| `id` | Integer | PK | |
| `artist_id` | Integer, FK → `artist.id` | No | |
| `platform` | Enum `social_platform` | No | Shared enum with `venue_social`. |
| `url` | String | No | |
| `label` | String | Yes | |

### `genre` / `artist_genre`

"Genre should be a tagging system, an artist can be tagged for multiple genres" — a shared, contributor-extendable vocabulary, per Section 6's multi-valued-dimension rule.

**`genre`**

| Column | Type | Nullable | Notes |
|---|---|---|---|
| `id` | Integer | PK | |
| `name` | String, unique | No | |

**`artist_genre`** (join table, composite PK)

| Column | Type | Nullable | Notes |
|---|---|---|---|
| `artist_id` | Integer, FK → `artist.id` | No | |
| `genre_id` | Integer, FK → `genre.id` | No | |

### `instrument` / `artist_instrumentation`

"A multiselect list of instruments and their count (like guitar x2)... a table that feeds this list but users can add an instrument."

**`instrument`**

| Column | Type | Nullable | Notes |
|---|---|---|---|
| `id` | Integer | PK | |
| `name` | String, unique | No | |

**`artist_instrumentation`** (join table)

| Column | Type | Nullable | Notes |
|---|---|---|---|
| `id` | Integer | PK | Own surrogate key rather than a composite one, since `(artist_id, instrument_id)` alone can't carry the count if the UI ever allows multiple entries of the same instrument at different counts; a single row per instrument per artist is the expected case. |
| `artist_id` | Integer, FK → `artist.id` | No | |
| `instrument_id` | Integer, FK → `instrument.id` | No | |
| `count` | Integer | No, default `1` | "guitar x2" |

### `member` / `artist_member`

"Members should be a table of its own so that a person can be a member of multiple artists."

**`member`**

| Column | Type | Nullable | Notes |
|---|---|---|---|
| `id` | Integer | PK | |
| `name` | String | No | |

**`artist_member`** (join table, composite PK)

| Column | Type | Nullable | Notes |
|---|---|---|---|
| `artist_id` | Integer, FK → `artist.id` | No | |
| `member_id` | Integer, FK → `member.id` | No | |

### `event`

"Event is a parent of Shows... should be used when it's a music festival or other situations where there are multiple shows." Not a v1 UI surface (`arch-initial.md` Section 7), but exists as a data entity per `requirements-initial.md`.

| Column | Type | Nullable | Notes |
|---|---|---|---|
| `id` | Integer | PK | |
| `name` | String | No | |
| `start_date` | Date | Yes | Derived: `min(show.date)` across associated shows. Recomputed when a member show's date changes, not independently editable. |
| `end_date` | Date | Yes | Derived: `max(show.date)`, same recomputation rule. |

The "must have more than one Show to be an Event" rule is an application-layer invariant, not a DB constraint — a `CHECK` can't easily express "at least two rows in a child table."

### `show`

Required field: **Date**. Several fields are described as "inherited by default from venue but can be overwritten... they remain empty unless there is an input that is different from the parent venue" — those are nullable columns that mean "use the venue's value" when null, and an explicit value when set.

| Column | Type | Nullable | Notes |
|---|---|---|---|
| `id` | Integer | PK | |
| `venue_id` | Integer, FK → `venue.id` | No | |
| `event_id` | Integer, FK → `event.id` | Yes | Null for a standalone show. |
| `date` | Date | No | * |
| `start_time` | Time | Yes | |
| `end_time` | Time | Yes | Left blank if unclear. |
| `age_restriction` | Enum `age_restriction` | Yes | Null = inherit from `venue.age_restriction`. |
| `serves_alcohol` | Boolean | Yes | Null = inherit from `venue.serves_alcohol`. |
| `setting` | Enum `setting` | Yes | Null = inherit from `venue.setting`. |
| `seating` | Enum `seating` | Yes | Null = inherit from `venue.seating`. |
| `admission_advance` | Numeric | Yes | Advance-purchase price. |
| `admission_day` | Numeric | Yes | Day-of price. |
| `free_admission` | Boolean | Yes | `CHECK (NOT (free_admission AND (admission_advance IS NOT NULL OR admission_day IS NOT NULL)))` — mirrors the internal-consistency rule agents validate against in `requirements-initial.md`. Absence of a price does *not* imply `true`. |
| `image_url` | String | Yes | Poster link. |
| `original_url` | Text | Yes | The venue page this show was most recently extracted from; overwritten on each successful reconcile, not a history — history lives in `audit_log`. |
| `status` | Enum `show_status` (`active`, `removed`; Beta6 adds `cancelled` and `postponed`, see "Beta6 additions") | No, default `active` | Soft delete per the reconciliation rule: a show missing from a subsequent fetch, within the date range that fetch covered, is marked `removed`, never hard-deleted. A cancelled or postponed listing the page marks is stored as `removed` too, with `cancelled` or `postponed` in the audit trail rather than a new status ([A5-D6: cancelled or postponed shows stored as removed]); a removed show that is listed again is set back to `active` ([A5-D7: re-listed removed show returns its row]). |

### `show_artist`

"Artists: artist performing. One or more. Each artist can have its own time... each artist can also have sequence number."

| Column | Type | Nullable | Notes |
|---|---|---|---|
| `show_id` | Integer, FK → `show.id` | No | Composite PK with `artist_id`. |
| `artist_id` | Integer, FK → `artist.id` | No | |
| `start_time` | Time | Yes | This artist's own set time, distinct from `show.start_time`. |
| `sequence_number` | Integer | Yes | Performance order; if the source listing doesn't specify one, the agent assumes an order from listing order (see `requirements-initial.md`, Agent Extraction: Fields). |

---

## 3. Agent workflow & audit domain

Covers `arch-initial.md` Section 7 end to end: runs, the append-only audit trail, new-venue submissions, flags, and contributor identity for anonymous/verified edits.

```mermaid
erDiagram
    VENUE ||--o{ AGENT_RUN : "processed by"
    AGENT_RUN ||--o{ AUDIT_LOG : "produces"
    CONTRIBUTOR ||--o{ AUDIT_LOG : attributes
    CONTRIBUTOR ||--o{ VENUE_SUBMISSION : submits
    CONTRIBUTOR ||--o{ FLAG : raises
    AGENT_RUN ||--o{ VENUE_SUBMISSION : validates
    AGENT_RUN ||--o{ FLAG : "consumes (triggers re-run)"
```

### `agent_run`

Represents one venue-processing cycle — the unit that `arch-initial.md` calls `parent_run_id`. Every fetch/extract/validate/reconcile attempt for that cycle, including retries, points back at one `agent_run` row.

| Column | Type | Nullable | Notes |
|---|---|---|---|
| `id` | Integer | PK | This is the `parent_run_id` referenced by `audit_log`. |
| `venue_id` | Integer, FK → `venue.id` | No | |
| `trigger` | Enum `run_trigger` (`scheduled`, `manual`, `submission`, `flag_threshold`) | No | "An admin can trigger a full run, or re-run a specific prior attempt, on demand"; flags "accumulate toward triggering a re-fetch... without requiring admin action." |
| `triggered_by` | Integer, FK → `contributor.id` | Yes | Set for `manual` triggers via the MCP admin server; null for `scheduled`. |
| `started_at` | Timestamptz | No | |
| `finished_at` | Timestamptz | Yes | Null while the run is in progress. |
| `app_env` | String(16) | Yes | Which environment wrote the run (`local`, `dev`, `staging`, `prod`). Added by C3 ([C3-D5: app_env column on agent runs]) as a plain nullable string, expand-only: null means recorded before C3 or the writer did not know. Dev and staging data is partly copied from production, so this is how a copied run is told apart from one that happened there. |
| `feature_flags` | JSONB | Yes | The feature-flag values the run ran under, as `{"worker.scheduled_runs": false}`: every flag Python can read, at environment level, snapshotted once when the worker started. Added by C3.1 ([C3.1-D3: where a run's flag record is kept], [C3.1-D15: what is recorded, and when]), expand-only like `app_env`. Null means recorded before C3.1 or the writer did not know (the eval harness); it never means "all off". Read with the `runs_by_feature_flags` saved query. |

### `audit_log`

Append-only. "Every agent action, automatic or manually triggered, is recorded in the audit trail, tied to the specific run that produced it" — and the same table records human edits and flags per Section 7's `source` column.

| Column | Type | Nullable | Notes |
|---|---|---|---|
| `id` | Integer | PK | |
| `run_id` | Integer, FK → `agent_run.id` | Yes | Null for a directly-authored human edit not tied to an agent run. |
| `attempt_number` | Integer | No, default `1` | Distinguishes retries within one `run_id`; never overwritten, per the append-only design. |
| `step_type` | Enum `step_type` (`fetch`, `extract`, `validate`, `reconcile`, `commit`, `escalate`) | No | Matches the pipeline graph in `arch-initial.md` Section 7. |
| `source` | Enum `audit_source` (`agent`, `user`) | No | |
| `entity_type` | Enum `entity_type` (`venue`, `artist`, `show`, `event`) | Yes | What this row acted on. |
| `entity_id` | Integer | Yes | Not a DB-level FK — the referenced row can later be genuinely deleted or belong to any of several tables, and the audit trail must survive that. |
| `outcome` | Enum `audit_outcome` (`inserted`, `updated`, `removed`, `no_op`, `escalated`) | Yes | Populated on `reconcile`/`commit` rows. |
| `model_used` | String | Yes | Populated on agentic `extract`/`validate`/`reconcile` rows. |
| `confidence` | Numeric | Yes | Same scope as `model_used`. |
| `previous_value` | JSONB | Yes | Snapshot of the affected row before this action — what a `revert` action restores. |
| `new_value` | JSONB | Yes | Snapshot after. |
| `snapshot_key` | String | Yes | R2 object key for the page snapshot, populated on `fetch` rows since C9 ([C9-D5: snapshot key layout]): `venues/<venue_id>/<fetched_on>-run-<run_id>.html`, in a bucket that is already per environment. NULL when no store is configured (a laptop), when the fetch failed, or when the write failed (then `detail.snapshot_error` holds `{kind, code, message}`). The row's `detail.snapshot` holds `{bytes, sha256}` of exactly the bytes stored, so a row can be checked against its object by re-hashing it. |
| `contributor_id` | Integer, FK → `contributor.id` | Yes | Self-reported attribution for `source = 'user'` rows; null for anonymous edits. |
| `session_hash` | String | Yes | Hashed session/IP, populated for `source = 'user'` rows regardless of whether an email was given. |
| `created_at` | Timestamptz | No | |

### `contributor`

*Not built in Beta (Ari, December 14, 2026; `beta-build-plan.md` `Beta-D6`): a visitor has no cookie, no session and no identity, so this table waits for [DEF-76: Email identity, verification and contribution history]. Before that (December 12, 2026) only the anonymous session was to be built.*

Backs the anonymous-session-first, optional-email identity model in `arch-initial.md` Section 7: "An email is optional at edit time... verification is what unlocks a contribution-history page and a later magic-link login."

| Column | Type | Nullable | Notes |
|---|---|---|---|
| `id` | Integer | PK | |
| `session_hash` | String, unique | No | Hashed anonymous session identifier; this is the durable key, independent of whether an email is ever attached. |
| `email` | String | Yes | Set the first time a contributor supplies one. |
| `email_verified_at` | Timestamptz | Yes | Null until the verification link is followed; the edit that prompted it already applied regardless. |
| `created_at` | Timestamptz | No | |

### `venue_submission`

*Deferred December 12, 2026: venue suggestions are out of Beta ([DEF-75: Venue suggestions, checked by an agent]).*

"Any user can submit a new venue (name and calendar URL, at minimum)... its own audit trail entries... likely its own review queue."

| Column | Type | Nullable | Notes |
|---|---|---|---|
| `id` | Integer | PK | |
| `name` | String | No | |
| `calendar_url` | String | No | |
| `status` | Enum `submission_status` (`pending`, `accepted`, `invalid`) | No, default `pending` | Accepted automatically when the validation run finds credible shows; no human review gate by default. |
| `submitted_by` | Integer, FK → `contributor.id` | Yes | |
| `run_id` | Integer, FK → `agent_run.id` | Yes | The fetch/extract/validate run that assessed this submission. |
| `resulting_venue_id` | Integer, FK → `venue.id` | Yes | Set once `status = 'accepted'`. |
| `created_at` | Timestamptz | No | |

### `flag`

*Deferred December 12, 2026: visitor flags are out of Beta ([DEF-78: Visitor flags on shows]).*

"Any user can flag a specific show or venue as incorrect; flags accumulate toward triggering a re-fetch and re-extraction of that item, without requiring admin action."

| Column | Type | Nullable | Notes |
|---|---|---|---|
| `id` | Integer | PK | |
| `entity_type` | Enum `entity_type` (`venue`, `show`) | No | Only these two are flaggable per the spec. |
| `entity_id` | Integer | No | |
| `reason` | Text | Yes | |
| `flagged_by` | Integer, FK → `contributor.id` | Yes | |
| `consumed_by_run_id` | Integer, FK → `agent_run.id` | Yes | Set once accumulated flags cross the re-trigger threshold and fire a run, so the same flags aren't counted twice toward a later threshold. |
| `created_at` | Timestamptz | No | |

---

### Departures made when this was implemented (milestone A1)

The migration `5e652b75cd03` follows the sections above except for the following. Reasoning and
the two review rounds are in `docs/dev/implementations/alpha/a1-data-layer.md`.

- **`agent_run.triggered_by` and `audit_log.contributor_id` are omitted.** Their FK target,
  `contributor`, is deferred, so they can't be created as specified. Add them with that table.
- **`audit_log.session_hash` is omitted.** It is populated only for `source = 'user'` rows, and user
  edits are deferred; an always-NULL column is worse than its absence. `snapshot_key` was the one
  always-NULL column that *was* kept, because the R2 snapshot write had a defined place in A4; C9 writes it
  (`docs/dev/implementations/alpha/c9-r2-snapshots.md`).
- **`created_at` / `updated_at`** are on `metro`, `venue`, `event`, `show` and `artist`, but not on
  `show_artist` (pure join), `audit_log` (append-only; `created_at` only) or `agent_run` (its own
  `started_at` / `finished_at`). `updated_at`'s refresh-on-update is SQLAlchemy-side only; no trigger.
- **`audit_log.detail` (JSONB, nullable) is added by A4** (`a4-auditability.md`, [A4-D2: audit_log.detail JSONB column]; migration `67609c405218`).
  The typed columns say who and what kind; `detail` carries the evidence behind a step: validate's verdict and
  reasons, fetch's error, extract's route/tier and MongoDB staging-document id, escalate's reason. It is not
  `new_value`, which is what a future revert restores. The keys per step are listed in
  `agent_worker/audit.py` and read by `docs/dev/audit-queries.sql`.
- **`previous_value` / `new_value` are written by A6's commit** (`a6-commit.md`, [A6-D3: what a snapshot holds]), one row per show written. Each is the
  show as JSON: every `show` column except `created_at` / `updated_at` (`id`, `venue_id`, `event_id`, `date`, `start_time`,
  `end_time`, `age_restriction`, `serves_alcohol`, `setting`, `seating`, `admission_advance`, `admission_day`,
  `free_admission`, `image_url`, `original_url`, `status`) plus `lineup`, a list of `{artist_id, start_time, sequence_number}`
  in performance order. A price is a decimal string (`"20.00"`), times and dates are ISO strings. `previous_value` is null for
  an insert. A show that did not change writes no row (so `no_op` is not used by commit), a new artist gets a row of its own
  (`entity_type = artist`, `outcome = inserted`, `new_value = {id, name}`), and a show the database refused gets a row with no
  outcome and no snapshots whose `detail` names the show, the SQLSTATE and the error.
- **Precisions:** `show.admission_advance` / `admission_day` are `Numeric(10, 2)`;
  `audit_log.confidence` is `Numeric(4, 3)`.
- **Extra indexes:** `show (venue_id, date)` and `audit_log (run_id)`, plus the GIN indexes on
  `extra_metadata` that section 1 already calls for.
- **Server-side defaults** (not Python-side) for `show.status`, `venue.fetch_strategy`,
  `audit_log.attempt_number` and the timestamps, so raw SQL and the worker get them too.
- The `free_admission` CHECK is named `free_admission`, rendering as `show_free_admission_check`
  under the naming convention.

## 4. Enum reference

| Enum type | Values | Used by |
|---|---|---|
| `age_restriction` | `all_ages`, `twenty_one_plus` | `venue.age_restriction`, `show.age_restriction` |
| `setting` | `indoor`, `outdoor`, `both` | `venue.setting`, `show.setting` |
| `seating` | `standing`, `seated`, `both` | `venue.seating`, `show.seating` |
| `venue_type` | `bar`, `club`, `theater`, `coffeehouse`, `arena`, `park`, `other` | `venue.venue_type` |
| `fetch_strategy` | `http`, `browser` | `venue.fetch_strategy` |
| `social_platform` | `instagram`, `youtube`, `tiktok`, `facebook`, `x`, `spotify`, `bandcamp`, `soundcloud`, `other` | `venue_social.platform`, `artist_social.platform` |
| `artist_format` | `solo`, `duo`, `trio`, `band` | `artist.format` |
| `artist_repertoire` | `original`, `cover`, `both_other` | `artist.repertoire` |
| `show_status` | `active`, `removed` (Beta6 adds `cancelled`, `postponed`) | `show.status` |
| `run_trigger` | `scheduled`, `manual`, `submission`, `flag_threshold` | `agent_run.trigger` |
| `step_type` | `fetch`, `extract`, `validate`, `reconcile`, `commit`, `escalate` | `audit_log.step_type` |
| `audit_source` | `agent`, `user` | `audit_log.source` |
| `audit_outcome` | `inserted`, `updated`, `removed`, `no_op`, `escalated` | `audit_log.outcome` |
| `entity_type` | `venue`, `artist`, `show`, `event` | `audit_log.entity_type`, `flag.entity_type` (subset: `venue`, `show`) |
| `submission_status` | `pending`, `accepted`, `invalid` | `venue_submission.status` |

### Beta4 additions (planned, not built; December 14, 2026)

**How the planned additions are documented.** Each "additions" section below is a plan for one Beta milestone, written before the code exists, so it is kept apart from the tables in §2 and §3 above, which describe what is built. Each opens with **what changes**: a **new table** (all its columns are listed), or **added columns or enum values** on a table that already exists. **The ERDs above show only built tables, so a planned table is not drawn yet.** When a milestone builds its additions, that milestone's change folds them into the main tables, the enum reference and the ERDs, and deletes its "additions" section, as A1's departures were folded in; until then this section is the record. (Ari asked on December 17, 2026 whether the main documentation is amended once a change is implemented: it is.)

What changes in the Beta4 additions: **one new table**, `review_item`; nothing else.

The review list for the admin app (`beta-build-plan.md`, [DEF-23: needs_review queue for reconcile's flagged decisions]; [Req-ADM-9: the admin app lists items that need review]). One new table, `review_item`, additive, so the previous code runs on the new schema.

| Column | Type | Nullable | Notes |
|---|---|---|---|
| `id` | Integer | PK | |
| `kind` | Enum (`needs_review`; Beta9 adds `unsettled_suggestion`, `proposed_hint`, `uncertain_split`) | No | One table for every kind of "a person should look at this", so the list is built once. |
| `status` | Enum (`open`, `seen`, `dismissed`) | No, default `open` | Changed in the database in Beta4; the dashboard only displays it. |
| `show_id` | Integer, FK to `show.id` | Yes | The show the item is about, when it has one. |
| `run_id` | Integer, FK to `agent_run.id` | Yes | The run that raised it. |
| `detail` | JSONB | No | What the item says: for `needs_review`, the reconcile decision (its action, reason and date). |
| `created_at`, `updated_at` | DateTime | No | |

How a show flagged on every night's run is filed only once is open for the milestone plan (a unique key on show and kind while the item is open is the likely shape). Nothing else changes: the dashboard's run and change data is read from `agent_run` and `audit_log` as they are.

### Beta6 additions (planned, not built; December 14, 2026)

What changes here: **an added enum value** (`show_status`). Beta6's other additions are still described in §5, in its first bullet (the richer listing fields: `show.ticket_url`, `show.doors_time`, `show.description`, pricing text, and a **new table**, `venue_space`, with `show.space_id`), and are not drawn in the ERDs either. Folding those into this section is a gap, noted for Beta6's milestone plan.

- **`show_status` gains `cancelled` and `postponed`** (so `active`, `cancelled`, `postponed`, `removed`), for `Req-SHW-1` (`beta-build-plan.md` `Beta-D5`). A cancelled or postponed listing is stored with its own status, no longer as `removed` (A5-D6 is amended). The migration only adds enum values. The previous code's enum has two values and raises a lookup error on a row holding a third, so a rollback first runs `UPDATE show SET status = 'removed' WHERE status IN ('cancelled', 'postponed')` (`Beta-D2`).

### Beta9 additions (planned, not built; December 12, 2026)

Visitor corrections to shows (`beta-build-plan.md`, [DEF-11: Visitor corrections to shows, with Turnstile]). Four additions. What changes: **one new table** (`show_suggestion`), **one new table** for hints (`extraction_hint`), and **added columns** on `show` (`extracted_values`) and `artist` (`status`); the table's own notes say which.

**`show_suggestion`** holds a visitor's correction until it is validated. It has typed header columns and one JSONB of the changed fields, not a copy of the `show` table: every field added to `show` would otherwise need a migration here too, a null could not tell "unchanged" from "cleared", and a suggestion is short-lived (the `show` table and `audit_log` hold the truth afterwards).

| Column | Type | Nullable | Notes |
|---|---|---|---|
| `id` | Integer | PK | |
| `show_id` | Integer, FK → `show.id` | No | |
| `status` | Enum (`pending`, `confirmed`, `applied_unverified`, `rejected`, `unsettled`, `stale`) | No, default `pending` | `applied_unverified` is the page neither confirming nor contradicting, on fields trusted without a check (start, end and door time, room, pricing); `unsettled` is the same on any other field, so it is not applied and waits for a person; `stale` is the show having changed since `base_values` was taken. |
| `changes` | JSONB | No | Only the changed fields, `{field: new value}`, and the lineup as a list. Its shape is checked on write by the same Pydantic model that validates an extracted show; a field present with a null means "cleared". |
| `base_values` | JSONB | No | The same fields as they were when the suggestion was made, to show a diff and to detect `stale`. |
| `run_id` | Integer, FK → `agent_run.id` | Yes | The validation run. |
| `created_at`, `validated_at` | Timestamptz | `validated_at` yes | |

**`extraction_hint`** holds a per-venue note for the extractor.

| Column | Type | Nullable | Notes |
|---|---|---|---|
| `id` | Integer | PK | |
| `venue_id` | Integer, FK → `venue.id` | No | |
| `text` | Text | No | Written by the validation agent, never copied from visitor text. |
| `status` | Enum (`proposed`, `approved`, `disabled`) | No, default `proposed` | The extractor uses only `approved` hints. `disabled` keeps the row. |
| `source_suggestion_id` | Integer, FK → `show_suggestion.id` | No | Where the hint came from. |
| `created_at` | Timestamptz | No | |

**`show.extracted_values`** (JSONB, nullable) holds the value the extractor last returned for each tracked field, never shown to a visitor. Reconcile compares each night's listing with it instead of with the stored value, so a visitor's correction (a stored value that differs from this column) stays until the page changes what the extractor reads (`beta-build-plan.md` `Beta-D7`). A null means "treat extracted as equal to stored", so existing shows need no backfill. It is additive: the previous code ignores it.

**`artist.status`** (`active`, `assumed_invalid`; default `active`) is a new column. An artist replaced by a confirmed correction, whose only show that was, is marked `assumed_invalid` and hidden; it is never deleted. An artist a person has filled in is never marked. A separate rule hides any artist with no valid show in the metro ([Req-ART-11: an artist is listed only with an existing show in the metro]); the stub state ([Req-ART-7: unenriched artist stubs and merging duplicates]) could share this column.

---

## 5. Open questions / deferred

Carried forward from `requirements-initial.md` and `arch-initial.md` — not modeled above, on purpose (all deferred items are indexed in `docs/dev/deferred.md`; where this list and `arch-initial.md` Section 11 repeat each other, Section 11 is the owner):

- **Richer show listings: ticket link, door time, description, room, pricing detail** (added November 4, 2026, Ari, while labelling new venues for C5; extended the same day after Hook & Ladder). The first three are fields venues state that we don't carry; the last two are shapes the current columns can't hold. All three would be shown to visitors, and none is modeled: the `show` table has no column for them, and the extraction schema has no field. Deferred, not rejected: changing the schema or the extraction prompt before C6's accuracy numbers settle would make C5's baseline and C6's gate incomparable with A2.1's 56 of 60, and every new extracted field needs labels too (`arch-initial.md` Section 11 has the consequences). The candidates:
  - **`show.ticket_url`** (Text, nullable). The page where a ticket can be bought, distinct from `original_url`, which is the calendar page the show was found on. Likely the cheapest to add, because calendar plugins publish it as structured data (schema.org `offers.url`), which the JSON-LD route can read in code with no model ([A2.1-D4: structured data first, model as fallback]). It also bears on show identity: `requirements-initial.md` says listings under one time or ticket link are a single multi-artist show, a rule the extraction can't apply by link today.
  - **`show.doors_time`** (Time, nullable). When doors open, as opposed to `start_time`, when the music starts. The extraction schema deliberately tells the model that `time` is "not when doors open" (a listing like "Doors 7 / Show 8" is common), so doors are ignored today rather than missing. A new field would need the model to tell the two apart reliably.
  - **`show.description`** (Text, nullable). The listing's own text about the show. Free text is the riskiest of the three under the accuracy standard (wrong never), so if built it should copy the page's words and not summarise them. Today descriptions are read for judgements such as cancelled status and then dropped.
  - **Rooms: a `venue_space` table and `show.space_id`.** Hook & Ladder has a Theater, a Zen Arcade and Under The Canopy, and Underground Music Cafe has several spaces. A venue lists its spaces (name, optional capacity, seating, setting, age restriction) and a show points at one; `NULL` means the whole venue or none stated (Hook & Ladder lists its "Sleepy Weekend" in "The Hook and Ladder Event Center", the whole building). The existing inherit-from-venue rule gains a level: a show takes seating, setting and age from its space, then from its venue. A known list per venue lets validation reject an invented room, which a free-text `show.room` could not, and the rooms differ in seating, so the defaults matter. Not chosen: free-text `show.room` (display only, no defaults, nothing to validate against). Simultaneous shows in two rooms already reconcile, because pairing is by shared acts and not by `(date, time)` alone (`reconcile.match_shows`, [A5-K1: composite-key match of listings to stored shows]). Open question for the UI: a separate calendar column per room, or a label inside the venue's column (`requirements-initial.md`, the calendar layout).
  - **Pricing detail: keep `admission_advance`, `admission_day` and `free_admission`; add `show.admission_text` first and `show.admission_options` later.** The scalars power filters and sorting and the free-versus-price CHECK, and the October 10 rule in `requirements-initial.md` maps onto them. Hook & Ladder prices by ticket type and by where you buy, with a seat limit ("RESERVED SEAT: $32 ADV (Box Office) / $36 ADV (Online) / $39 DOOR (limited to 48 seats); GA: $22 / $25 / $29"), which two numbers cannot hold. `admission_text` (Text) copies the page's words and is displayed as written, with no parsing risk. `admission_options` (JSONB, versioned, validated by a Pydantic model because Postgres will not check it) would hold tiers, each with prices by channel (box office, online, door), timing (advance or day) and an optional seat limit. It follows Section 1's rule that speculative fields land in JSONB before they graduate; `show` has no `extra_metadata` column yet. Needs a headline rule when built (recommended: the cheapest tier's online advance price and its door price fill the scalars). A structured parse of messy pricing text risks a wrong value under the accuracy standard (wrong never), which is why the verbatim text goes first.
- **Artist "stub" state.** A boolean or status flag marking agent-created, unenriched Artist records — called out as a possible v2 feature in `requirements-initial.md`. No column added yet.
- **Artist de-duplication / merge.** Merging two Artist records discovered to be the same act after the fact. Distinct from `audit_log`'s revert capability; nothing in this schema covers it yet.
- **Per-record protection tiers.** `arch-initial.md` Section 11 flags a repeatedly-vandalized record possibly needing identification-gated or admin-only editing. Worth reserving a column for later, not built.
- **Contributor trust tier.** Verified contributors whose flags count more toward the re-trigger threshold — natural extension of `contributor.email_verified_at`, not built.
- **Multi-metro scoping enforcement.** The `metro_id` split between metro-scoped and global tables exists in this schema but isn't enforced beyond the FK itself (e.g., no row-level security).
- **Vector search embeddings.** Deferred until chat-based search is built (`arch-initial.md` Section 6, Upstash Vector) — not part of this Postgres schema.
