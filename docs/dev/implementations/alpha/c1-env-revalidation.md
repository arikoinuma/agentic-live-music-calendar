# Hosted-state re-validation (C1)

The result of milestone C1 in `alpha-deployment-plan.md` §6: what the hosted
services actually look like, checked by hand on the dates below, with secrets
redacted. Each row is **Verified** (observed), a **Finding** (observed, and it
changes something), or **Open** (not checked yet). The plan's §1.1 and §1.2 list
what was assumed before this file existed.

Never paste a connection string or password here. For Neon, reach the database
with a one-command override (`DATABASE_URL=… uv run alembic current`), never by
editing `apps/api/.env`, and use the `postgresql+asyncpg://` prefix without the
`sslmode` / `channel_binding` query parameters (`docs/dev/notes.md`).

## Summary

| Provider | Status | Result |
|---|---|---|
| Neon | Finding | Branch was archived for inactivity; it holds no tables and no migrations |
| Atlas (MongoDB) | Finding | Cluster had paused and was restarted by hand; one user; M0 limits recorded |
| Railway | Verified, cost pending | Hobby plan, one environment, healthy; variables are `DATABASE_URL` and `MODEL_NAME`; usage too new to project |
| Vercel | Finding | Production has `API_BASE_URL`; Preview is disabled with no variables |
| GitHub ruleset | Verified | `main` requires all five checks |
| DeepInfra | Verified | Account created |
| Cloudflare (R2) | Deferred | Not needed until C9 |
| Domain | Deferred | Not chosen ([Dep-D7: DNS host: nameservers pointed at Vercel]); everything proceeds on `*.vercel.app` |

## Neon

Checked October 22, 2026.

- **Branch state:** the branch showed as archived due to inactivity. The first
  connection from the laptop succeeded and woke it.
- **Migrations:** `alembic current` printed nothing after its two `INFO` lines,
  so no revision is recorded. `env-setup.md` had left Neon on the first
  migration; in fact it is on none.
- **Tables:** `select count(*) from information_schema.tables where
  table_schema = 'public'` returned `0`. Per-table row counts are therefore
  moot: there are no tables.
- **Consequence:** the production API's `/health/db` passing says nothing about
  the schema, because it only runs `SELECT 1`. C2's pre-merge step has to run
  `alembic upgrade head` and the seed against the right Neon branch before the
  routers move onto Postgres (`alpha-deployment-plan.md` §5.2, C2). [Dep-D12: Production shows an empty calendar until a worker run fills it]'s
  expectation of "an empty calendar until a worker run populates Neon" holds,
  with the added fact that there is no schema at all yet.
- **Credentials:** the database password was pasted into a chat session during
  this check. Reset it in Neon (Roles → reset password) before C2 puts data
  there, then update Railway's `DATABASE_URL`.
- **Open:** compute hours used, branch count and the plan's limits (free tier),
  and whether idle pooled connections keep the compute awake ([Dep-D9: Cost and cron: persistent dev and staging on Railway, only production scheduled]).
- **C2, October 27, 2026 (reported by Ari; `c2-api-reads-database.md`, step 10):** the production Neon
  branch was migrated and seeded with the one-command override from the C2 branch (`alembic upgrade head`,
  then `scripts.seed`), and the seed data is present. This branch's API, run locally against Neon, answered
  the route checks as expected: the metro and the seeded venues, and empty shows, artists and months (the
  empty calendar Dep-D12 accepts until a worker run). The password reset from the Credentials note above is
  reported done, and Railway's `DATABASE_URL` was updated to match (Ari, October 28). `alembic upgrade
  head` ran the three migrations in order (`db2aedec0bb9`, `5e652b75cd03`, `67609c405218`), and the venue
  table holds four venues (the seed list: The White Squirrel Bar, 7th St Entry, Mortimer's, The Terminal Bar).

## Atlas (MongoDB)

Checked October 22, 2026.

- **Cluster state:** Finding. The M0 cluster had paused and had to be restarted
  by hand; it is running now. This confirms the plan's worry (§1.2, Risks): a
  worker's first hosted run after a quiet spell would fail on connect. C3
  checks it again, and C8's plan has to say what keeps it from pausing or how a
  run copes.
- **Users:** one database user, `arikoinuma_db_user`.
- **Free-tier limits (M0):** 512 MB storage, shared RAM and vCPU, 500 maximum
  connections, no auto-scaling, no backups unless added at $3.00/month, no
  uptime SLA. Flex (from $0.011/hour, capped at $30/month, 5 GB) is the next
  tier up and not needed. [Dep-D10: One account per provider, with separate resources per environment]'s database-per-environment on one cluster
  fits if the total stays under 512 MB (raw staging documents only, no page
  snapshots; those go to R2 in C9).

## Railway

Partly checked October 22, 2026: signed in, subscribed to the $5 Hobby plan, one
environment (Production). A second environment can be added with variables
copied from Production; not done yet, because it would change the usage being
measured for the cost finding.

- **Status:** Verified. The service is Active and deployed the latest changes.
  The CLI was not used; these were read from the dashboard.
- **Variables:** Verified. Two exist in Production, `DATABASE_URL` and
  `MODEL_NAME` (values not recorded). No `MONGODB_URI`, which a hosted worker
  needs (§1.1, "Worker and Mongo"), and no shared secret (C10).
- **Healthcheck path:** Verified empty. Railway isn't polling the API, so
  nothing on a timer keeps Neon awake from that side.
- **Health:** Verified. `/health` and `/health/db` both returned the success
  response. `/health/db` only runs `SELECT 1`, and Neon has no tables
  (see Neon above), so it is not evidence of a usable schema.
- **Usage:** the billing period is October 22 to November 22, started today.
  Current usage is $0.02 ($0.0186 for the `agentic-live-music-calendar-api`
  project) against $5.00 included, estimated bill $0.02. This is a few hours of
  an idle API, so it **cannot be projected yet**: re-read it after several days
  and take the daily rate. The Hobby plan includes up to 8 GB RAM, 8 vCPU and
  100 GB shared disk.
- [x] Re-read usage after a few days, with "Show Breakdown" open, to see which
      resource (memory, CPU, network) the idle API is spending on *(done October
      28, 2026: see "Cost finding" below)*
- [ ] Whether an idle service can sleep, and what a second environment's service
      adds (an always-on API per environment; not verified) *(Closed with the
      alpha, December 3, 2026, still unchecked for sleeping: the measured cost with
      staging and production running fits the plan's included usage,
      `arch-initial.md` §10.)*

## Vercel

Partly checked October 22, 2026: Preview and Development environments are
available (the plan allows no custom ones, as §1.1 says) but not configured and
have no domain.

- **Production:** Verified. `API_BASE_URL` is set.
- **Preview:** Finding. No variables are set and the environment is disabled.
  This matches §1.1's diagnosis that every preview build failed on a missing
  `API_BASE_URL`. C3 sets it for Preview.

## GitHub

- **Verified.** The `main` ruleset ("Basic Protection", 25204705) now requires
  all five checks: Python, JS, Contract, E2E and Designations. The first save
  attempt on October 22, 2026 did not take because the browser session was not
  fully signed in to GitHub; the second did (updated 22:36, read back with
  `gh api repos/<owner>/<repo>/rulesets/25204705`). It still has no `production`
  branch rule; that is C3's ([Dep-D8: Branch mapping: main deploys staging, the production branch deploys production]).

## Free-tier limits

- **Neon (Free plan, per project):** 1 GB storage, autoscaling to 2 CU,
  **100 compute hours a month**, 10 branches. The Build plan ($10/month) has
  always-on compute, 250 compute hours and 5 GB.
- **Atlas M0:** see Atlas above.
- **Railway Hobby:** $5.00 usage included, 8 GB RAM, 8 vCPU, 100 GB shared disk.
- **R2:** deferred to C9. *Read from Cloudflare's pricing page for C9 (November 18 and 19, 2026; fetched and summarized by a small model, so as summarized):* 10 GB-month Standard storage, 1 million Class A and 10 million Class B operations a month, egress free; usage past that is billed ($0.015 per GB-month), and the page does not say writes are rejected. Per account, not per bucket. A payment method on file may be required to enable R2 ([C9-U2: Cloudflare needs payment method], unverified). Checked against the real account at C9's Step 9.
- **[Dep-D9: Cost and cron: persistent dev and staging on Railway, only production scheduled]'s open question (idle connections): Verified, October 22, 2026.**
  100 compute hours is about four days of one always-on compute at 1 CU, so
  it mattered whether the API's pooled asyncpg connections keep Neon's compute
  awake. They don't. After a `/health/db` call on the Railway API, Neon's
  Monitoring page showed compute active for about four minutes and then
  inactive again, the same shape as the earlier bursts (about three minutes each
  after the `alembic` check and the SQL editor), while the API stayed deployed
  with its pool. Allocation during a burst was 0.25 CU, using about 0.01 vCPU.
  If Neon counts compute hours as CU times hours, 100 hours is about 400 hours
  of wall-clock time at 0.25 CU, so the "four days" above is the 1 CU worst case,
  not what this branch allocates; confirm that on Neon's usage page. Compute hours are
  therefore spent only on real queries, so idle environments cost nothing from
  the 100 hours. Not yet known: how many hours a daily worker run uses, and
  whether anything periodic (a Railway health check, a Vercel prerender)
  touches the database and keeps waking it. Read the compute-hours meter after
  a day to see the baseline.

## Cost finding (Dep-D9)

Written October 28, 2026, from Railway's usage page (reported by Ari, read from a
screenshot) and the limits above. **Provisional**: one week of an API with no
worker, so it is a baseline, not a forecast.

**Railway, production API, since October 22:** current usage $0.20 (memory $0.19,
CPU $0.01, egress $0.00); Railway's own estimate for the period is $0.37, which is
probably a straight-line extrapolation and so a floor. At Railway's memory price
(about $10 per GB-month, from memory, unchecked) $0.19 is an average of roughly
90 MB, or about $1 a month per always-on API. The RAM graph steps up near its right
edge (to about 1 GB); that is recent and unexplained, most likely C2's
database-backed routes.

| Item | Monthly estimate | Basis |
|---|---|---|
| Railway Hobby subscription | $5.00 (includes $5.00 of usage) | `Railway` section above |
| Production API | about $1 (floor $0.37) | measured above |
| Staging API | about $1 | same shape, assumed |
| Dev API | about $1 | same shape, assumed |
| Workers | unknown | bill only while running; C8 measures |
| Neon, Atlas M0, R2 | $0 | free-tier limits above; idle compute is not billed |
| **Three APIs, no worker** | **about $3 of the $5 included, so no cost beyond the $5** | |

**Where this breaks:** if resident memory per API settles near 1 GB instead of
about 100 MB, each API is about $10 a month and three do not fit. The worker's
cost is unmeasured. Railway's serverless (sleep when idle) setting is unchecked
and could lower the figure.

**Shape ([Dep-D9: Cost and cron: persistent dev and staging on Railway, only production scheduled]):** all three hosted environments fit the budget on this baseline.
Re-read this page a week after staging exists and drop `dev` to on demand
([C3-D1: cost finding and its effect]) if memory per API is climbing.
