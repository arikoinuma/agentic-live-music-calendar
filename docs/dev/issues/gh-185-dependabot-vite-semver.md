# GH-185: Dependabot alerts #223 (vite) and #224 (semver)

**Status:** PR open
**Date:** December 17, 2026
**Scope:** GH-185 ([#185](https://github.com/arikoinuma/agentic-live-music-calendar/issues/185)), covering Dependabot #223 (vite, critical, GHSA-p4f5-76q4-ffq7) and #224 (semver, medium, GHSA-rfgr-cjwv-66j6)
**Sources:** GitHub issue [#185](https://github.com/arikoinuma/agentic-live-music-calendar/issues/185), which names both alerts and sets the scope: bump vite to 8.3.7 in `apps/calendar` devDependencies, dedupe semver so no 6.3.1 remains, and change neither `apps/api` nor any production dependency
**Tier:** T1: a contained dependency change. It adds one direct devDependency pin and retargets two lock references. No code, API contract, migration or production declaration changes.
**Author model:** Claude (cloud session, December 17, 2026)
**Reviewer model:** a different model from the author's (plan-reviewer subagent, code review round 1, December 17, 2026)
**Branch / PR:** `gh-185-dependabot-vite-semver` / [#186](https://github.com/arikoinuma/agentic-live-music-calendar/pull/186) (draft)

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
  production `dependencies` of `calendar` and of `admin`: `next` → `styled-jsx` → `@babel/core` (a peer that pnpm
  installs). `apps/admin` is an untouched template with no v1 role (`AGENTS.md`, Layout). The patched copy now covers
  that path in both.

What "fixed" means: one vite, 8.3.7, in the lock; no `semver@6.3.1` in the lock; lint, types, unit tests and the
Playwright E2E pass; and the production dependency tree changes only through the semver retarget.

## Approach

T1 steps, in order:

1. Add `"vite": "8.3.7"` to `apps/calendar` `devDependencies`. The version is exact on purpose: the caret `^8.3.7`
   would let the lock float to 8.4.4, the newest 8.x on the registry, which is past the release the issue asks for.
2. Retarget semver with `pnpm update semver -r --lockfile-only`, not `pnpm dedupe`. `pnpm dedupe` removes
   `semver@6.3.1`, but it also moves production transitive patch versions: `source-map-js` 1.2.2 → 1.3.0 under `next` →
   `postcss` 8.5.23, and `@babel/parser`, `@babel/types` and `@babel/helper-string-parser` under `@babel/core`. The
   update changes only the two `semver: 6.3.1` references (`@babel/core` and `eslint-plugin-react`, now `6.3.2`) and
   removes the two `semver@6.3.1` entries. The `-r` flag is what reaches nested dependents; a test run without it changed
   nothing. The committed lock was first typed in by hand, then checked: `pnpm update semver -r --lockfile-only` run on
   `main` in a throwaway worktree produces the same file byte for byte, so the committed lock is pnpm's output.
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
  - The committed lock was typed by hand before `pnpm update semver -r --lockfile-only` was tried. The update reproduces
    it byte for byte (Approach step 2), so the committed file is what pnpm writes.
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
  consolidations that are not semver or vite:
  - `postcss` 8.5.32 (including the `apps/calendar` importer's own entry) and 8.5.34 → 8.5.35;
  - `@babel/parser` and `@babel/types` 7.29.9 and 7.29.8 → 7.29.11;
  - `source-map-js` under `postcss`;
  - under `eslint`: `@eslint-community/eslint-utils` 4.9.1 → 4.10.1, `@eslint-community/regexpp` 4.12.2 → 4.12.4 and
    `@types/estree` 1.0.8 → 1.0.10.

  They are out of scope for #185. A follow-up issue could take them, and some of them (the `postcss` and `@babel` ones)
  are production-tree versions. The `eslint` peer warning (`@eslint/js` 10 with eslint 9.39.1 in `packages/eslint-config`)
  is also on `main`.
- **Where to look hardest:** the lock, which was typed by hand and then matched against `pnpm update semver -r
  --lockfile-only` on `main` (byte-identical), and the claim that semver's 6.3.1 path is in the production dependency
  tree of `calendar` and `admin` (`pnpm why` labels it `dependencies`).

## Code review

### Round 1

**Scope:** commit `3642ac4` against `ee5ea05` (`origin/main`): `apps/calendar/package.json`, `pnpm-lock.yaml`,
`docs/dev/notes.md` and this record. Reviewer: the plan-reviewer subagent, a different model from the author's, December 17, 2026.

**What was checked and how.** Read `AGENTS.md`, `docs/dev/issues/README.md` and the full diff. On the branch:
`pnpm install --frozen-lockfile` ("Lockfile is up to date", passes); `pnpm why vite -r` lists `vite 8.3.7` only;
`pnpm why semver -r` lists `6.3.2` (59 lines) and `7.8.6` (11) and no `6.3.1`; `grep` finds no `semver@6.3.1`,
`semver: 6.3.1` or `vite@8.3.4` in the lock; `make designation-check BASE=ee5ea05` exits 0; `git diff ee5ea05..3642ac4
-- apps/api` is empty, and the only `package.json` change is the new `vite` devDependency. In a throwaway `git worktree`
(removed afterwards): at `3642ac4`, `pnpm install --lockfile-only` leaves the lock unchanged and `pnpm dedupe --check`
reports only non-semver, non-vite consolidations; at `ee5ea05`, `pnpm why semver -r` shows `semver 6.3.1` under
`dependencies` (`next` → `styled-jsx` → `@babel/core` peer) for both `calendar` and `admin`, `pnpm why vite -r` shows
`vite 8.3.4`, and `pnpm dedupe --check` lists the moves the record names. The lock's own `vitest@5.1.0` entry gives the
peer range `vite: ^6.4.0 || ^7.0.0 || ^8.0.0`, which accepts 8.3.7, so no override is needed. Also at `ee5ea05`:
`pnpm update semver -r --lockfile-only` (pnpm 9.0.0, the repo's `packageManager`) yields a lock identical to this
branch's (see CR1-1). `make check` and `make e2e` were not re-run by the reviewer; the author's results are taken as reported.

**Counts:** 0 blocker, 1 should-fix, 3 nit. **Verdict:** proceed after fixes. The lock change is correct and limited
to its scope, and the production tree changes only through the semver retarget. The fixes are to the documentation.

| # | Sev | Finding | Evidence | What goes wrong | Resolution |
|---|---|---|---|---|---|
| CR1-1 | should-fix | The new `docs/dev/notes.md` entry says `pnpm update <name>` cannot retarget a transitive copy, and the record frames the semver change as a necessary hand edit. `pnpm update semver -r --lockfile-only` does retarget the transitive copy and changes nothing else. | CONFIRMED: in a worktree at `ee5ea05` with pnpm 9.0.0, `pnpm update semver -r --lockfile-only` produced a lock identical to this branch's. | Future agents would hand-edit a generated lockfile when a pnpm command does it reproducibly. | Fixed: the notes entry is rewritten to recommend `pnpm update <name> -r --lockfile-only`; Approach step 2, Departures and Where to look hardest now say the committed lock matches that command's output, byte for byte. |
| CR1-2 | nit | The production-path claim named only `calendar`; `admin` has the same path. | CONFIRMED: `pnpm why semver -r` at `ee5ea05` and `3642ac4`. | The record undercounted the affected importers. | Fixed: the Issues bullet and Where to look hardest now name `calendar` and `admin`, and say `admin` is an untouched template with no v1 role. |
| CR1-3 | nit | The "Left alone" list omitted three consolidations that `pnpm dedupe --check` reports under eslint. | CONFIRMED: `pnpm dedupe --check` in the worktree at `3642ac4`. | A follow-up issue built from the list would miss them. | Fixed: `@eslint-community/eslint-utils`, `@eslint-community/regexpp` and `@types/estree` are now listed. |
| CR1-4 | nit | The new `notes.md` section was preceded by two blank lines. | CONFIRMED: `git diff ee5ea05..3642ac4 -- docs/dev/notes.md`. | Cosmetic only. | Fixed: the extra blank line is removed with the rewrite of CR1-1. |

**Rejected:** none. The reviewer's `make check` and `make e2e` results were not re-run, by instruction; the author's results stand.
