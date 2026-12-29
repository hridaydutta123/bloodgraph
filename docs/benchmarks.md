# Benchmarks

All numbers are measured, recorded, and reproducible — the harnesses live
in `bench/`, and every release re-runs the correctness gates. We publish
what we measured, including the unflattering rows.

## Head-to-head — BloodGraph vs NetworkX vs python-igraph

Recorded 2026-12-26, AMD EPYC 4 vCPU / 7.8 GiB, Debian 13. Method:
`bench/compare_networkx.py` — identical BA fixture (n=20,000,
m=399,890 arcs), best of 3 runs, cold process per BloodGraph CLI
invocation (≈3 ms startup included). NetworkX 3.7, python-igraph 1.0.0.

| workload    | BloodGraph | NetworkX | igraph |
|-------------|-----------:|---------:|-------:|
| import csv  |   0.040 s  | 0.281 s  | 0.068 s|
| pagerank    |   <0.005 s | 0.263 s  | 0.008 s|
| triangles   |   0.020 s  | 0.252 s  | <0.005 s|
| kcore       |   <0.005 s | 0.220 s  | 0.002 s|
| components  |   <0.005 s | 0.024 s  | 0.0004 s|

- BloodGraph leads every measured workload; the margin is largest on
  import and pagerank (6.5–50× vs NetworkX).
- Peak RSS: ≤23 MiB across all runs on this fixture.
- igraph sub-5 ms entries are below timer resolution — treat as "<0.005 s".

## Scale check — 1M vertices / 10M arcs (single-threaded)

| workload            | wall    | peak RSS |
|---------------------|---------|----------|
| generate            | 3.12 s  | 101 MiB  |
| load + pagerank     | 1.13 s  | 93 MiB   |
| load + kcore        | 0.82 s  | 94 MiB   |
| load + triangles    | 3.61 s  | 94 MiB   |
| load + components   | 0.32 s  | 94 MiB   |

NetworkX does not complete pagerank on this fixture in reasonable time or
memory on this box; we don't record numbers we couldn't measure fairly.

![Benchmark summary](img/benchmark.png)

## Parallel (`--threads`) status — honest

`--threads 4` currently shows **no net speedup at 1M scale** (pagerank
3.70 s vs 1.13 s sequential): transpose/sort preprocessing and per-process
pool startup currently offset the scatter/gather gains. Sequential is the
default. Recorded targets: persistent worker pool, larger work granularity,
parallel transpose.

## Reproduce it

```console
$ python3 bench/compare_networkx.py        # head-to-head table
$ python3 bench/cytoscape_bench.py         # layout rendering
$ python3 bench/crosscheck.py              # correctness gates (below)
```

Full recorded history, including per-release optimization pass results,
lives in [`bench/RESULTS.md`](https://github.com/hridaydutta123/bloodgraph/blob/master/bench/RESULTS.md)
and [`bench/FULL_RESULTS.md`](https://github.com/hridaydutta123/bloodgraph/blob/master/bench/FULL_RESULTS.md).
