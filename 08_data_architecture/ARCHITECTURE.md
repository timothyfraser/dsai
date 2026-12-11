# ARCHITECTURE.md (worked example: the traffic counts system)

A worked example for a traffic counts system, as a team might design it when a
deployed app must show new rows without a redeploy. It is an example to read and to run the
checks on, not the instructor's design.

## Drawing

The cylinder is a database; the star marks the source of truth. GitHub draws this block as a diagram.

```mermaid
flowchart TD
  S[Brussels traffic API] --> J[Ingest job]
  J --> T[("traffic ★ (Postgres)")]
  T --> A[Our API]
  A -- cache job --> B[JSON files in a bucket]
  P[Page] -- asks --> A
  B -- read via the API --> P
```

## Stores

| Store | Holds | Role | Rebuild or backup | Writers | Readers |
|---|---|---|---|---|---|
| Supabase Postgres table `traffic` | one row per monitor per minute: vehicles, speed, occupancy | source of truth | an export to CSV in object storage, restore tested with `psql -f restore.sql` | the ingest job, on the server | the API, on the server |
| Supabase Postgres table `monitors` | monitor id, name, location | source of truth | seeded from `data/monitors.csv` in git by `python3 seed_monitors.py` | the team, by pull request to `data/monitors.csv` | the API; the browser, read only |
| JSON files `hourly/<monitor>.json` in object storage | the API's hourly answers, each with `built_at_utc` | derived | `python3 build_cache.py --all` | the cache job | the page, only through the API's redirect |
| Postgres table `run_records` | one row per model call: prompt version, model, input id, output, time, cost | source of truth | included in the export | the API, on the server | the team, in the Supabase dashboard |

## Decision

**Chosen:** a hosted Postgres database (Supabase free plan) as the source of truth for `traffic`.

**Alternative 1:** keep the database file in git; it wins for a class demo with one writer and no deployed reader.

**Alternative 2:** CSV files in git, one per day; they win when a person edits a small table by hand and wants a reviewable diff.

**Reason:** new rows arrive all day and the deployed app must see new rows without a redeploy; a file in git cannot do that, and Postgres takes many writers and a clear list of who writes and who reads.

**Evidence:** 59,420 rows took 8.1 MB, far under the free plan's 500 MB database limit, and a database file in git adds a full new copy to history on every commit.
