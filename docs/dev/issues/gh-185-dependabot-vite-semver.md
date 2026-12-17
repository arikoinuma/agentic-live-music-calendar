# GH-185: Dependabot alerts #223 (vite) and #224 (semver)

**Status:** Code review
**Date:** December 17, 2026
**Scope:** GH-185 ([#185](https://github.com/arikoinuma/agentic-live-music-calendar/issues/185)), covering Dependabot #223 (vite, critical, GHSA-p4f5-76q4-ffq7) and #224 (semver, medium, GHSA-rfgr-cjwv-66j6)
**Sources:** GitHub issue [#185](https://github.com/arikoinuma/agentic-live-music-calendar/issues/185), which names both alerts and sets the scope: bump vite to 8.3.7 in `apps/calendar` devDependencies, dedupe semver so no 6.3.1 remains, and change neither `apps/api` nor any production dependency
**Tier:** T1: a contained dependency change. It adds one direct devDependency pin and retargets two lock references. No code, API contract, migration or production declaration changes.
**Author model:** Claude (cloud session, December 17, 2026)
**Reviewer model:** a different model from the author's (plan-reviewer subagent, code review round 1, December 17, 2026)
**Branch / PR:** `gh-185-dependabot-vite-semver` / draft PR (link added once opened)

**Designations.** Review items here are bare (`CR1-2`). Outside this record they are `GH-185-CR1-2`
(`docs/dev/issues/README.md`, `docs/dev/conventions.md`).

## Issues

### GH-185: Dependabot #223 (vite) and #224 (semver)

Baseline on `main` (ee5ea05), read from `pnpm why` and the lockfile before any change:

- **vite 8.3.4** is reached only through `vitest` 5.1.0's peer. `apps/calendar` does not declare vite, and nothing in it
  imports `vite` (`vitest.config.ts` imports `vitest/config`). Every vite path is a devDependency path.
- **vitest 5.1.0 accepts 8.3.7.** Its peer range is `vite: ^6.4.0 || ^7.0.0 || ^8.0.0`, checked against the registry, so
  no pnpm override is needed.
- **semver 6.3.1** is used by `@babel/core` 7.29.7 and `eslint-plugin-react` 7.37.5. Both declare `^6.3.1`, which admits
  the patched 6.3.2 that the lock already contains.
- **The issue's "dev-only" framing is not exact for semver.** `pnpm why semver -r` puts the 6.3.1 path under the
  production `dependencies` of `calendar`: `next` → `styled-jsx` → `@babel/core` (a peer that pnpm installs). The patched
  copy now covers that path too.

What "fixed" means: one vite, 8.3.7, in the lock; no `semver@6.3.1` in the lock; lint, types, unit tests and the
Playwright E2E pass; and the production dependency tree changes only through the semver retarget.

## Approach

T1 steps, in order:

1. Add `"vite": "8.3.7"` to `apps/calendar` `devDependencies`. The version is exact on purpose: the caret `^8.3.7`
   would let the lock float to 8.4.4, the newest 8.x on the registry, which is past the release the issue asks for.
2. Retarget semver, not `pnpm dedupe`. `pnpm dedupe` does remove `semver@6.3.1`, but it also moves production transitive
   patch versions: `source-map-js` 1.2.2 → 1.3.0 under `next` → `postcss` 8.5.23, and `@babel/parser`, `@babel/types` and
   `@babel/helper-string-parser` under `@babel/core`. The chosen edit is limited to the two `semver: 6.3.1` references
   (`@babel/core` and `eslint-plugin-react`), which become `6.3.2`, and to the two `semver@6.3.1` entries, which are
   removed. This is a hand edit of a generated file, the only one in this change. `pnpm install --frozen-lockfile`
   accepts it, `pnpm install --lockfile-only` leaves it unchanged, and `pnpm why` shows the result.
3. No override. Both steps above resolve on their own declared ranges.

The "fails first" checks, run on `main` before any edit: `pnpm why vite -r` shows vite 8.3.4, and `pnpm why semver -r`
shows a 6.3.1 path under `@babel/core` and `eslint-plugin-react`. Both are the failing state this change removes.

Test approach: no new test. This is a dependency-only change, so the existing suites are the regression net. The
checks are the lock-level `pnpm why` results and the lint, types, unit and E2E suites.

## Plan review

Not run. T1 does not require a plan review (`docs/dev/issues/README.md`).

## Implementation log

### Round 1

- **Scope:** diff base `origin/main` (`ee5ea05`). Files touched: `apps/calendar/package.json` (one line, `vite`),
  `pnpm-lock.yaml` (the vite and semver entries only; see Departures), `docs/dev/issues/gh-185-dependabot-vite-semver.md`
  (this record), `docs/dev/notes.md` (one note).
- **Per issue:**
  - GH-185 / #223: vite 8.3.4 → 8.3.7, as a direct devDependency. `vitest`'s peer resolves to it, and the lock has one vite.
  - GH-185 / #224: `semver@6.3.1` removed from the lock. Its two dependents now use 6.3.2.
- **Departures from the approach:**
  - The semver change is a hand edit of `pnpm-lock.yaml`, not `pnpm dedupe`, for the reason in Approach step 2.
  - vite 8.3.7 declares a wider `@vitejs/devtools` peer range (`^0.7.1 || ^0.8.0`). That is the published metadata of
    8.3.7, not a choice made here.
- **Verification:**

  | Check | Result |
  |---|---|
  | `pnpm install --frozen-lockfile` | passes |
  | `pnpm turbo run lint check-types test` | 7 of 7 tasks pass; 40 test files, 662 tests |
  | `make e2e` (Playwright, `--trace off`) | 113 passed |
  | `pnpm why vite -r` | `vite 8.3.7` only (was `8.3.4`) |
  | `pnpm why semver -r` | `semver 6.3.2` and `7.8.6` only (was `6.3.1` present) |
  | `make check` | passes (exit 0): lint, types, contract current, Python 1796 passed and 20 skipped, unit 662, E2E 113 |

  Sandbox runs use Node 22; CI uses Node 24, so CI is the final check.
- **Left alone (already present on `main`, not caused by this change):** `pnpm dedupe --check` still reports duplicate
  consolidations that are not semver or vite: `postcss` 8.5.32 (including the `apps/calendar` importer's own entry) and
  8.5.34 → 8.5.35; `@babel/parser` and `@babel/types` 7.29.9 and 7.29.8 → 7.29.11; and `source-map-js` under `postcss`.
  They are out of scope for #185. A follow-up issue could take them, and would move production transitive versions.
  The `eslint` peer warning (`@eslint/js` 10 with eslint 9.39.1 in `packages/eslint-config`) is also on `main`.
- **Where to look hardest:** the hand edit of `pnpm-lock.yaml` (the only file not produced by pnpm), and the claim
  that semver's 6.3.1 path is in the production dependency tree (`pnpm why` labels it `dependencies`).

## Code review

