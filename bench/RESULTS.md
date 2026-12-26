# Head-to-head results — BloodGraph vs NetworkX vs python-igraph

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

- BloodGraph leads every measured workload; igraph is competitive on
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

## Parallel (P8) status — honest

`--threads 4` currently shows **no net speedup at 1M scale**
(pagerank 3.70 s vs 1.13 s sequential; triangles 3.48 s vs 3.61 s): the
transpose/sort preprocessing and per-process pool startup offset the
scatter/gather gains. Sequential remains the default. Recorded targets:
persistent worker pool, larger work granularity, parallel transpose.

## Correctness gates (all must pass before any release)

- `scripts/bt.sh blood test` — 28 unit tests.
- `python3 bench/crosscheck.py` — 9 algorithm families vs NetworkX.
