# Head-to-head results — BloodGraph vs NetworkX vs python-igraph

> Historical record. Current large-graph results: [SCALE_RESULTS.md](SCALE_RESULTS.md).

Recorded 2026-12-26, instabox sandbox, AMD EPYC 4 vCPU / 7.8 GiB, Debian 13.
Method: `bench/compare_networkx.py` — identical BA fixture (n=20,000,
m=399,890 arcs), best of 3 runs, cold process per BloodGraph CLI invocation
(process startup ≈3 ms included). Libraries: NetworkX 3.7 (pure Python +
SciPy), python-igraph 1.0.0 (C core).

| workload    | BloodGraph | NetworkX | igraph |
|-------------|-----------:|---------:|-------:|
| import csv  |   0.040 s  | 0.281 s  | 0.068 s|
| pagerank    |   <0.005 s | 0.263 s  | 0.008 s|
| triangles   |   0.020 s  | 0.252 s  | <0.005 s|
| kcore       |   <0.005 s | 0.220 s  | 0.002 s|
| components  |   <0.005 s | 0.024 s  | 0.0004 s|

- (Corrected 2026-12-29: this said BloodGraph leads every workload. The table shows
  igraph ahead on triangles, k-core and components.) igraph is competitive on
  triangles/kcore/components at this scale, BloodGraph's margin is largest
  on import and pagerank (6.5–50× vs NetworkX).
- Peak RSS: BloodGraph ≤23 MiB across all runs on this fixture.
- Numbers are best-of-3 on an idle 4-vCPU box; treat igraph sub-5 ms entries
  as "< timer resolution".

## Scale check — BA n=1,000,000 / m=9,999,970 arcs (single-threaded)

| workload            | wall    | peak RSS |
|---------------------|---------|----------|
| generate            | 3.12 s  | 101 MiB  |
| load + pagerank     | 1.13 s  | 93 MiB   |
| load + kcore        | 0.82 s  | 94 MiB   |
| load + triangles    | 3.61 s  | 94 MiB   |
| load + components   | 0.32 s  | 94 MiB   |

NetworkX does not complete pagerank on this fixture in reasonable
time/memory on this box (pure-Python graph build alone exceeds several
minutes); we do not record numbers we could not measure fairly.

## Job-level benchmarks — 2026-12-29

Whole tasks as a user runs them: process startup, graph build, analysis,
output. Harness: `bench/job_bench.py` (each competitor is a cold process,
including Python startup and imports; peak RSS via `/usr/bin/time -v`).
Same box as above (AMD EPYC 4 vCPU / 7.8 GiB, Debian 13). BloodGraph runs
from its native `.bgraph` store — import once, analyze many times; the
libraries re-parse the same CSV edge list on every run.

| job | bloodgraph | python-igraph | NetworkX |
|---|---:|---:|---:|
| cold start | **~3 ms** | 0.66 s | 0.25 s |
| import 1M-edge CSV | **0.55 s / 29 MiB** | 1.00 s / 265 MiB | 3.41 s / 352 MiB |
| ~~analyze job @ BA 100k*~~ WITHDRAWN | ~~0.54 s / 101 MiB~~ | 25.4 s / 165 MiB | 257.5 s / 488 MiB |
| pagerank @ BA 1M** | **0.52 s / 94 MiB** | 4.26 s / 1009 MiB | 31.5 s / 2740 MiB |

\* **Withdrawn 2026-12-29:** bloodgraph ran label propagation here, not Louvain, with
modularity near zero, so this row compared different algorithms.
analyze job = top-5 pagerank + Louvain communities + GraphML export.
BloodGraph also re-exports (3 cold invocations total, peak shown); the
libraries export JSON in-process.

\** pagerank @ 1M: libraries include the graph build from the 10M-arc CSV;
bloodgraph loads the pre-imported store (the 0.55 s import above is the
one-time cost). Memory: bloodgraph 29× and igraph 11× below NetworkX here.

Scale ladder, bloodgraph single-threaded (BA m=5, from native store):

| n | pagerank | k-core | components | peak RSS |
|---|---:|---:|---:|---:|
| 100k | 0.07 s | 0.01 s | 0.00 s | 12 MiB |
| 500k | 0.21 s | 0.13 s | 0.05 s | 49 MiB |
| 1M | 0.52 s | 0.34 s | 0.11 s | 94 MiB |

Reading (the honest version):

- igraph is the strong library competitor; bloodgraph's whole-job margin
  over it is dominated by graph construction and process setup, not the
  C-core analyses themselves.
- The 2026-12-26 note below said NetworkX could not complete pagerank at
  1M on this box. Measured now: it completes in 31.5 s using 2740 MiB —
  the old note was too pessimistic and is superseded. The gap that
  remains is memory (29×) and total job time (60×).

## Parallel (P8) status — honest

`--threads 4` currently shows **no net speedup at 1M scale**
(pagerank 3.70 s vs 1.13 s sequential; triangles 3.48 s vs 3.61 s): the
transpose/sort preprocessing and per-process pool startup offset the
scatter/gather gains. Sequential remains the default. Recorded targets:
persistent worker pool, larger work granularity, parallel transpose.

## Correctness gates (all must pass before any release)

- `scripts/bt.sh blood test` — 28 unit tests.
- `python3 bench/crosscheck.py` — 9 algorithm families vs NetworkX.
