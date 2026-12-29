# Core Web Vitals lab baseline

The "before" picture that Drop B compares against, taken before Beta6 changes the pages ([Beta3-D12: lab baseline is a repeatable script]; [Req-ANL-5: Core Web Vitals measured]). These are **lab** numbers from one machine. Real visitors' numbers come from Search Console and the analytics service.

## How to take it

From the repo root, once for production and once for staging, on the same machine:

```bash
make lighthouse-baseline SITE=https://msp.pebblebeats.com COMMIT=$(git rev-parse origin/production)
```

**Staging needs upcoming shows first.** Its scheduled runs are off, so its pages empty out as dates pass, and the script stops with "No shows on the home page". Fill it with a manual worker run (`docs/dev/environments.md`, "Starting a run").

Staging needs two secrets, because it has two locks: the site's own password, and Vercel's login in front of it, which a script gets past with the project's "Protection Bypass for Automation" secret (`docs/dev/environments.md`, "Releasing"). Run these one at a time, in the same terminal. Each `read` line waits silently: paste the secret and press Enter. `export` then keeps it for the commands after it.

```bash
read -rs VERCEL_AUTOMATION_BYPASS_SECRET; export VERCEL_AUTOMATION_BYPASS_SECRET
```

```bash
read -rs LIGHTHOUSE_GATE_PASSWORD; export LIGHTHOUSE_GATE_PASSWORD
```

```bash
make lighthouse-baseline SITE=https://msp.staging.pebblebeats.com COMMIT=$(git rev-parse origin/main)
```

Neither secret lands in your shell history. Close the terminal afterwards to forget them. Each run appends a section below: five runs per page, the median of each number. A lab run has no interaction, so Total Blocking Time (TBT) stands where INP would.

**Once analytics is on, these runs are counted as visits** (about 30 page views per run of the script), so take them on a quiet day and remember it when reading that day.

Compare by page type, and read the show count beside each: a day with twice the shows is a heavier page, not a slower site.

## Records
