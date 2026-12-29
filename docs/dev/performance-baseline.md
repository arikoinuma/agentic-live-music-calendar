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

## 2026-12-29: https://msp.pebblebeats.com

Commit served: `6e75f8bc3dafdda05ade7f2ae1dafa7af70685eb`. Lighthouse 13.9.1, mobile settings, HeadlessChrome/156.0.8078.4, median of 5 runs. Machine: Apple M1 Pro.

| Page | Address | Shows | LCP (ms) | CLS | TBT (ms) |
|---|---|---|---|---|---|
| home | https://msp.pebblebeats.com/ | 15 | 2161 | 0.000 | 18 |
| day | https://msp.pebblebeats.com/day/2026-12-31 | 4 | 822 | 0.000 | 30 |
| venue | https://msp.pebblebeats.com/venue/1 | 10 | 826 | 0.000 | 28 |
| artist | https://msp.pebblebeats.com/artist/283 | — | 825 | 0.000 | 11 |
| show | https://msp.pebblebeats.com/show/156 | 1 | 2184 | 0.000 | 84 |

## 2026-12-29: https://msp.staging.pebblebeats.com

Commit served: `cf15f5ac7ae5a26853f58fbd12ca6ef34e4c9c3e`. Lighthouse 13.9.1, mobile settings, HeadlessChrome/156.0.8078.4, median of 5 runs. Machine: Apple M1 Pro.

| Page | Address | Shows | LCP (ms) | CLS | TBT (ms) |
|---|---|---|---|---|---|
| home | https://msp.staging.pebblebeats.com/ | 17 | 2585 | 0.000 | 14 |
| day | https://msp.staging.pebblebeats.com/day/2026-12-31 | 4 | 814 | 0.000 | 17 |
| venue | https://msp.staging.pebblebeats.com/venue/1 | 12 | 812 | 0.000 | 59 |
| artist | https://msp.staging.pebblebeats.com/artist/158 | — | 818 | 0.000 | 81 |
| show | https://msp.staging.pebblebeats.com/show/69 | 1 | 2544 | 0.004 | 53 |
