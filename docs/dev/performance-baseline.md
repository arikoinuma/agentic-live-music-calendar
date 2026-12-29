# Core Web Vitals lab baseline

The "before" picture that Drop B compares against, taken before Beta6 changes the pages ([Beta3-D12: lab baseline is a repeatable script]; [Req-ANL-5: Core Web Vitals measured]). These are **lab** numbers from one machine. Real visitors' numbers come from Search Console and the analytics service.

## How to take it

From the repo root, once for production and once for staging, on the same machine:

```bash
make lighthouse-baseline SITE=https://msp.pebblebeats.com COMMIT=$(git rev-parse origin/production)
```

Staging is also behind Vercel's own login. First load its bypass secret for this terminal only (`docs/dev/environments.md`, "Releasing", says where it lives):

```bash
read -rs VERCEL_AUTOMATION_BYPASS_SECRET; export VERCEL_AUTOMATION_BYPASS_SECRET
```

```bash
LIGHTHOUSE_GATE_PASSWORD=<staging gate password> make lighthouse-baseline SITE=https://msp.staging.pebblebeats.com COMMIT=$(git rev-parse origin/main)
```

Type the password on the command line only; it is not stored anywhere by the script. Each run appends a section below: five runs per page, the median of each number. A lab run has no interaction, so Total Blocking Time (TBT) stands where INP would.

**Once analytics is on, these runs are counted as visits** (about 30 page views per run of the script), so take them on a quiet day and remember it when reading that day.

Compare by page type, and read the show count beside each: a day with twice the shows is a heavier page, not a slower site.

## Records
