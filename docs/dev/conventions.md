# Conventions

How this repo writes things down. `AGENTS.md` holds the rules agents must follow; this file
explains the reasoning and the details, for anyone reading code or docs. Language style
lives in `docs/references/`; this file covers what applies across the whole repo.

## Designations: bare inside the defining document, scoped everywhere else

A designation is a short ID that points at a decision, a finding, a gap, or a review item.
The same ID can mean different things in different documents: `D5` is act conventions in A2.1,
the larger-model tier in A3, and sample rows in B3. So the rule is one line: inside the document
that defines an ID it is written bare, and from any other document, or in code and tests, it
carries that defining document's scope.

### Scopes

| Scope | Defined in |
|---|---|
| `v0.1` | `docs/dev/alpha-build-plan.md` (v0.1 is the alpha; the plan's header says so) |
| `Dep` | `docs/dev/alpha-deployment-plan.md` (its plan-level decisions, `Dep-D1`; each C milestone in it gets its own scope when planned) |
| `Beta` | `docs/dev/beta-build-plan.md` (its plan-level decisions, `Beta-D1`; each `Beta<n>` milestone in it gets its own scope when planned) |
| `Beta1` | `docs/dev/implementations/beta/beta1-release-tooling.md` |
| `Beta2` | `docs/dev/implementations/beta/beta2-code-quality.md` |
| `Beta3` | `docs/dev/implementations/beta/beta3-usage-analytics.md` |
| `Beta7` | `docs/dev/implementations/beta/beta7-add-venues.md` |
| `A1` | `docs/dev/implementations/alpha/a1-data-layer.md` |
| `A2` | `docs/dev/implementations/alpha/a2-extraction-schema.md` |
| `A2.1` | `docs/dev/implementations/alpha/a2.1-extraction-reliability.md` |
| `A3` | `docs/dev/implementations/alpha/a3-validation-and-retry.md` |
| `A4` | `docs/dev/implementations/alpha/a4-auditability.md` |
| `A5` | `docs/dev/implementations/alpha/a5-reconcile.md` |
| `A6` | `docs/dev/implementations/alpha/a6-commit.md` |
| `A7` | `docs/dev/implementations/alpha/a7-testing.md` |
| `B2` | `docs/dev/implementations/alpha/b2-routes-and-data-loading.md` |
| `B3` | `docs/dev/implementations/alpha/b3-the-calendar.md` |
| `B4` | `docs/dev/implementations/alpha/b4-detail-pages.md` |
| `B5` | `docs/dev/implementations/alpha/b5-frontend-testing.md` |
| `B6` | `docs/dev/implementations/alpha/b6-accessibility-and-e2e.md` |
| `C2` | `docs/dev/implementations/alpha/c2-api-reads-database.md` |
| `C3` | `docs/dev/implementations/alpha/c3-environments-and-deploy.md` |
| `C3.1` | `docs/dev/implementations/alpha/c3.1-feature-flags.md` |
| `C4` | `docs/dev/implementations/alpha/c4-metro-hosts.md` |
| `C5` | `docs/dev/implementations/alpha/c5-pipeline-eval-harness.md` |
| `C5.1` | `docs/dev/implementations/alpha/c5.1-model-eval-layout.md` |
| `C6` | `docs/dev/implementations/alpha/c6-hosted-inference.md` |
| `C6.1` | `docs/dev/implementations/alpha/c6.1-embedded-events-reader.md` |
| `C7` | `docs/dev/implementations/alpha/c7-pipeline-eval.md` |
| `C8` | `docs/dev/implementations/alpha/c8-worker-on-railway.md` |
| `C9` | `docs/dev/implementations/alpha/c9-r2-snapshots.md` |
| `C10` | `docs/dev/implementations/alpha/c10-wiring-and-guard-rails.md` |
| `C11` | `docs/dev/implementations/alpha/c11-go-live.md` |
| `PQR1` | `docs/dev/review/2026-11-06-python-code-quality-review.md` (Python Quality Review, round 1) |
| `DEF-<n>` | `docs/dev/deferred.md`, the register of everything decided to come back to (`DEF-1`); rows keep the plan-level ID (`C9-DF1`) of the document that owns the reasoning |
| `GH-<n>` | GitHub issue `<n>` in this repository (the number is GitHub's own); its resolution record is `docs/dev/issues/gh-<n>-<slug>.md` |
| `ISS-<n>` | an issue Ari described, with no review or GitHub issue behind it; numbered in order of its record in `docs/dev/issues/` |
| `Req` | `docs/arch/requirements-master.md`, the current requirements (`Req-CAL-3`); its change-log rows are `Req-LOG-<n>`. `requirements-initial.md` is frozen and defines no IDs. Its capability codes are the table in that document |

Beta milestones are numbered `Beta1`, `Beta2`, … so `Beta-D1` is a plan-level decision and `Beta1-D1` is milestone 1's. **The numbers follow the build order** (Ari, December 12, 2026): a milestone's number says when it is built, so a reader never has to look up whether `Beta6` comes before `Beta4`. A milestone added later takes a decimal, as the alpha did (`A2.1`, `C6.1`): `Beta4.1` is built after `Beta4` and before `Beta5`. A reorder renumbers everything in one mechanical commit, and the build plan's §2 "Formerly" column keeps the old number for anyone who meets it in an older record. They are not `D<n>`, the next letter after the alpha's A, B and C, because `D` is also the decision form (`D1-D5` would read as two things), and not `E` or `R` for the same reason with experiments and readings.

Future milestones use their own IDs (`B6`, `C2`, …) the same way. A code quality review in `docs/dev/review/` takes
`PQR<round>` as its scope, and numbers its findings `PQR<round>-<n>` with no letter (`PQR1-4`), so a later review
round (`PQR2-4`) can be told apart from this one.

**Issue records** (`docs/dev/issues/`) keep the ID their issue came with: a review finding stays `PQR1-4`, a GitHub
issue is `GH-17`, a described issue is `ISS-3`. (`GH-17` is the repo's searchable form; GitHub itself links only
`#17`, so a PR body or commit message that should link the issue writes `#17` as well, as in `Closes #17`.) A record defines its own plan-review and code-review items, written bare
inside the record (`CR1-2`). Everywhere else they take the record's **lead issue** (the first in its scope) as their
scope: `PQR1-4-CR1-2`, `GH-17-CR1-1`, `ISS-3-PR1-2`. `docs/dev/issues/README.md` has the rest of the issue track.

### Forms

| Form | Means | Example | Defined in |
|---|---|---|---|
| `<scope>-D<n>` | a decision | `A2.1-D5` | that plan's decision table |
| `<scope>-E<n>` | an experiment or lever | `A2.1-E1` | that plan's experiment table |
| `<scope>-F<n>` | a failure found in an eval, or a finding from a scan or check | `A2-F9`, `B6-F2` | that plan's failure table or findings table |
| `<scope>-S<n>` | a sampling or design lever | `A2-S6` | that plan's lever list |
| `<scope>-K<n>` | a fill-in step's key point | `A3-K2` | that plan's `[fill-in]` steps |
| `<scope>-T<n>` | a test row in a plan's test approach (the test file names it) | `C3.1-T2`, `C3-T6` | that plan's test-approach table |
| `<scope>-M<n>` | a mutation check: a deliberate break of the code under test that a named test must catch | `B5-M4` | that plan's mutation table (Verification) |
| `<scope>-Q<n>` | a question a measurement milestone answers | `C7-Q4` | that plan's questions table (Context) |
| `<scope>-R<n>` | a pre-registered reading: the rule, fixed before the runs, that turns a measurement into a recommendation | `C7-R3` | that plan's readings table |
| `<scope>-U<n>` | an unverified outside fact: something about a service we cannot read from the repo (Railway's behavior, a vendor's limit), written down with the step that checks it, and marked resolved or carried when that step has run | `C8-U1` | that plan's table of unverified facts (Context) |
| `<scope>-DF<n>` | a deferred item: something decided to come back to, written down with why it can wait and what reopens it, and not built | `C9-DF1` | that plan's "Deferred" section |
| `<scope>-PR<round>-<n>` | a plan-review item | `A3-PR1-3` | that plan's Plan review rounds |
| `<scope>-CR<round>-<n>` | a code-review item | `A3-CR1-3` | that plan's Code review rounds |
| `v0.1-G<n>` | a known gap in the catalogue | `v0.1-G6` | `alpha-build-plan.md` §1.3 |
| `Req-<CAP>-<n>` | a feature-level requirement; `<CAP>` is a capability's three-letter code (`CAL`, `SHW`, `EXT`) | `Req-SHW-4` | `requirements-master.md` §3 |
| `Req-LOG-<n>` | a change to a requirement's meaning, with the old wording quoted | `Req-LOG-2` | `requirements-master.md` §4 |

### Why `K` and `v0.1-G`

- **`K` is for key points.** A fill-in step's gap is a key point of interest, so it's a key
  point. Numbering makes the order visible, so `A3-K2` is the second key point in A3.
- **`v0.1-G` ties the catalogue to a version.** The catalogue lives in the alpha plan, so its
  gaps belong to v0.1. A later version can keep its own catalogue without renumbering.
- Together they separate the two kinds of "gap". The catalogue is `v0.1-G…`, and fill-in
  steps are `…-K…`. Neither is a bare letter any more. Inside its own plan, K1 is written bare, like any other ID the plan defines.

### Mapping from the old gap letters

Fill-in gaps used to be lettered A–E. They're now numbered:

| Old | New |
|---|---|
| `Gap A` | `K1` |
| `Gap B` | `K2` |
| `Gap C` | `K3` |
| `Gap D` | `K4` |
| `Gap E` | `K5` |

So `A3-Gap-B` (`classify_page`) is now `A3-K2`.

### Rules

1. **The scope is the document that defines the ID, not the one that cites it.** `S6` is
   defined in A2's lever list, so it is `A2-S6` even where A2.1 cites it.
2. **Scope cross-references, not in-file items.** Inside the document that defines an ID, a
   bare ID is fine: `D3` in A1 is A1's own D3, so it stays `D3`. Only a reference to another
   document's item carries its scope, for example `A2.1-D3` written in A1. Code, tests and code
   comments always scope, **even when they implement the one plan in view**, since they cite plans
   rather than define them (`A5-D7` in `reconcile.py`, never `D7`).
3. **Write the token form:** `A2.1-D5`, with no space and no comma. It is one token, so it
   can be searched for, and a reader sees it as one thing.
4. **Review items say which review they belong to.** A plan has two kinds of review round,
   `PR` for plan review and `CR` for code review, and each numbers its rounds from 1. So
   `A3-PR1-3` is A3's plan-review round 1, item 3, and `A3-CR1-3` is its code-review round 1,
   item 3. Items with no round number get one assigned in their plan before they are cited.
5. **The catalogue is versioned.** Outside `alpha-build-plan.md`, write `v0.1-G6`, never `G6`.
   Inside the build plan, the catalogue is its own, so a bare `G6` stays.

### Checking

**For new work, run the branch check.** It looks only at the lines a branch adds, so the exceptions below don't get in
the way. It is part of `make check` and its own CI job (pull requests only), so a bare designation fails the PR:

```
make designation-check                  # base: where this branch left origin/main
make designation-check BASE=<commit>    # an explicit base, e.g. the diff base a milestone's Implementation log names
```

Fetch `origin/main` first; a stale one makes the base too old and the check flags other people's lines. `BASE` is the diff base the milestone's Implementation log names, if you need an explicit one. The script is `scripts/check_designations.py`: it reads
the added lines (committed, uncommitted and new files), skips the plan files under `docs/dev/implementations/` and the issue records under `docs/dev/issues/` (they
define their own IDs, so bare is right there), and flags `D`, `E`, `F`, `S`, `G`, `K` and `PR`/`CR` tokens with no
scope. A token that is not a designation (a ruff code, "S3") is silenced with `designation-ok` on the line, or `noqa`.
Its default base is the merge-base with `origin/main`, which is only right when a branch holds one milestone; CI always passes the PR's own base.

**To audit the whole repo,** this search finds bare designations. It excludes the virtualenv, caches, and generated
files:

```
grep -rnE --exclude-dir=.venv --exclude-dir=node_modules --exclude-dir=.mypy_cache \
  --exclude-dir=__pycache__ --exclude-dir=.next -I \
  '(^|[^A-Za-z0-9._-])(D|E|F|S|G|K)[0-9]+([^0-9]|$)|Gap[s]? [A-E]\b' .
```

A hit inside the document that defines the ID is fine. Any other hit is a cross-reference
that needs its scope. The exceptions below are the only expected hits.

## Glosses: a short label stored with each definition

A bare ID tells a reader nothing about what it is, so a citation carries a **gloss**: a short phrase saying what
the item is about, in brackets right after the ID:

```
[A6-D1: audit row for shows that didn't change]
```

**A gloss is stored once, at the definition.** The defining document holds the gloss; every citation copies it
exactly. A gloss paraphrases the defining text. It is a label, not a new name, and the ID stays the identifier.
Because citations must match the definition, a reworded gloss shows up as a mismatch instead of drifting silently.

### Where a gloss goes in a definition

The gloss comes **before** the description it summarises, because it is the label a reader scans for.

| Definition | Layout | Example |
|---|---|---|
| Table row (decision, key point, mutation, experiment, catalogue) | `ID`, then `Gloss` as the second column | `\| D1 \| Gloss \| Question \| … \|` |
| Review table row | `#`, then `Gloss`, before the finding text | `\| # \| Gloss \| Sev \| Finding \| … \|` |
| Heading or bold lead (`### D1 — …`, `**D7. …**`) | The heading or lead keeps its own text, with no length limit. A `**Gloss:**` line sits directly under it, before the body | `**Gloss:** single price goes to admission advance` |
| Bullet lead (`- **K1 — …**`) | A `**Gloss:**` line directly under the lead, before the rest of the bullet | as for headings |

The heading or lead and the gloss are separate. The gloss is short; the heading is not restricted.

### Where and how often a citation carries a gloss

| Where | Gloss at |
|---|---|
| Docs (`docs/`) | The first mention of each ID in each section. A section starts at every Markdown heading, at any level. |
| Code comments and docstrings | The first mention of each ID in each comment block: a run of consecutive full-line `#` comments, a trailing `#` comment, or one docstring. |

Later mentions in the same section or block stay bare. A block that opens with its own label (`# A5-K1: pairing
listings …`, or a docstring starting `A5-D1: …`) is a heading for that block, not a citation, so it is not glossed.
Backticked citations are glossed too (`` `A4-D2` `` becomes `[A4-D2: …]`, without the code span). Other code spans are not touched.

### Rules

- **Length of a gloss:** a short noun phrase, about 3 to 7 words, not a question. It says what the item is about.
- **One source:** the gloss text is written at the definition. A citing document copies it; it never writes its own.
- **Already scoped tokens are glossed as written.** A token that carries its scope (`C9-DF1`, `A6-K1`) is never scoped
  again. Only a bare token gets a scope, from the rules above. `C9-C9-DF1` is a bug, not a new form.
- **Review items are glossed too.** A plan-review or code-review item (`A3-PR1-3`, `A3-CR1-3`) gets its gloss in its
  review table, as described above.
- **Milestone-local forms are glossed at their own rows.** A mutation check (`-M`), a test row (`-T`), an unverified
  fact (`-U`), a question (`-Q`), a reading (`-R`) or a deferred item (`-DF`) takes its gloss from the table in the plan
  that defines it.
- **Lint and tool codes are not designations.** `E501`, `F401` and `S105` match the shape of a bare form, but they are
  ruff rule IDs. A bare `F` or `E` with three or more digits is a tool code, so it is never glossed. If a line uses a
  short form that is not a designation, mark it `designation-ok` (or `noqa` in Python) rather than changing the code.
- **Code comments are edited under the comment-only rule** (see `AGENTS.md`, "Comment-only passes must not change code"):
  the syntax tree, ignoring comments and docstrings, must be unchanged before and after, and `make check` must pass.

### Checking

`scripts/check_glosses.py` compares every citation with its definition. It reports a citation whose definition has no
gloss, a citation whose gloss differs from the definition's, and a definition that has no gloss where one is expected.
It is a report until the documentation sweep is complete. It is not yet part of `make check`.

What the report does not see today, kept out on purpose so that a gate would not fail builds before the existing comments had been gone through (Ari, December 22, 2026; tracked as [DEF-87: Checking glosses in code comments]): code comments outside `apps/api/agent_worker/` and `apps/api/app/` (so `apps/api/scripts/`, the Makefile and the workflow files), a citation written alone in brackets without its gloss, and the three build-plan decisions that have no stored gloss (the report lists those). Beta1's review pass glossed every file that milestone changed, by hand and with throwaway scripts; the files older than Beta1 have not had that pass.

## Known exceptions

- **Code not yet converted.** The docs use the new forms. Most code and tests still use the
  earlier scheme until they are converted.
- **Quoted history.** Where a document quotes old scaffold text (for example
  `(Ari) — Gap X. Lesson:`), the quote stays as written.
- **String literals.** The label notes in `apps/api/agent_worker/model_eval/labels.py` and two
  `argparse` help strings in `model_eval/run_eval.py` still use bare IDs. They are data and
  user-facing text, so they're converted separately from the comment-only passes.

## Terms

- **Capability** is something the app can do or guarantee (show a calendar, keep stored shows current, limit abuse).
  Requirements are grouped by capability, each with a three-letter code in `requirements-master.md`, and the grouping
  does not depend on whether an agent does the work. **Workstream** is where work is done (Pipeline, Product, and so on;
  the table below: an area of the code and the services around it). Both are meant to last. They slice the app
  differently on purpose: a capability says *what*, a workstream says *where*, and one requirement can span
  workstreams. **Never store a workstream on a requirement**: its ID is permanent, but which code builds it changes when
  the code is reorganized. Find the workstream through the requirement's `Built by` milestone.

  The workstreams are defined here, once. Plans and registers cite this table and do not redefine it:

  | Workstream | What it is | Where it lives |
  |---|---|---|
  | **Pipeline** | The agent worker: fetch, extract, validate, reconcile, commit | `apps/api/agent_worker/` |
  | **Product** | The data model, API and public calendar | `apps/api/app/`, `apps/calendar/`, `app/schemas.py` and the generated contract |
  | **Platform** | Security and access for anonymous users | The API and the Next.js request path |
  | **Operations** | Hosted services, CI and runbooks | Railway, Vercel, Neon, R2, `.github/`, `Makefile` |
  | **Admin** | The operator-facing surface | `apps/admin/` (an untouched template today, `arch-initial.md` §7) and the MCP admin server |
  | **Quality** | Conventions and review findings that cut across the repo | The whole repo |

  A workstream is added or renamed in this table, in the same change that first uses the new name.
- **Feature flag** is a named on/off switch for a behavior that must differ by environment or be switchable without a
  code change (`app/flags.py`, `docs/dev/environments.md` "Feature flags"; C3.1). **"Flag" alone** is a user flagging a
  wrong listing (`arch-initial.md` §7), and `RunTrigger.FLAG_THRESHOLD` means that. Write "feature flag" for the toggle.
