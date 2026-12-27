# BloodGraph benchmark baseline (v0.1.0, 2026-12-26)

Machine: instabox sandbox, AMD EPYC, 4 vCPU, 7.8 GiB RAM, Debian 13.
Engine: single-threaded, Blood 0.0.23 (native, release build).
Method: `/usr/bin/time -v` peak RSS and wall clock; graph from
`bloodgraph generate --model barabasi-albert --nodes 1000000 --m 5 --seed 42`,
persisted to `.bgraph` (cold start each run: load included in timings).

## Graph: 1,000,000 vertices / 9,999,970 arcs (undirected BA)

| workload                  | wall    | peak RSS  |
|---------------------------|---------|-----------|
| generate (in-memory)      | 3.12 s  | 101 MiB   |
| load + pagerank           | 0.73 s  | 93 MiB    |
| load + kcore              | 0.44 s  | 94 MiB    |
| load + triangles          | 2.9–3.1 s | 96 MiB  |
| load + components         | 0.18 s  | 94 MiB    |

NOTE (v0.15.0): pagerank/kcore/components rewritten with direct indexing in
hot loops (bounds-checked .get() eliminated) — 35–46% faster; triangles via
sorted-adjacency intersection. Earlier rows superseded.

NOTE (2026-12-26): fixture regenerated with the fixed preferential-attachment
generator (the earlier fixture was seed-hub skewed, max degree 833k vs the
correct ~3.5k; timings above supersede all earlier rows). See RESULTS.md for
head-to-head numbers vs NetworkX and igraph.

## Storage

- `.bgraph` for the graph above: **47,999,920 bytes = 48.0 MB**
  = 24 B header + (n+1)×8 offsets + m×4 targets — no overhead beyond raw CSR.
- Executable: **404 KB** stripped.

## Optimization history (P5)

- v0.1.0 initial: generate 1.29 s / 158 MiB — edge bank was 2×arcs×8 B.
- v0.1.0 opt 1: replaced edge bank with a Fenwick degree sampler (exact
  linear preferential attachment, O(log² n) per pick) and shrank the edge
  list to (u32,u32) pairs: **103 MiB peak (-35%)** at 1.97 s (slower per
  pick; acceptable trade on objective #1). Re-validated vs NetworkX.

## Import (v0.1.1)

Fixture: 124 MB CSV, 4,000,000 vertices / 16,000,000 arcs (dense integer ids 0..4M).

| import path                      | wall    | peak RSS  |
|----------------------------------|---------|-----------|
| pre-streaming (full text in RAM) | —       | >350 MiB est. |
| streaming, interning path        | 14.3 s  | 468 MiB   |
| streaming + dense numeric fast path | 8.3 s | 215 MiB  |

Dense path applies when ids are integers with max <= 4x line count: no ID
table, no stored labels (vertex labels are the integer ids).

## Known hotspots (next P5 targets)

1. Generation peak is now the (u32,u32) edge list itself (8 B/edge);
   streaming CSR construction would remove it entirely.
2. Triangles at 2.57 s — restrict neighbor scans to the oriented
   sub-range (deg-sorted adjacency).
3. Sparse or non-integer imports still build a Map<str,u64> ID table
   (~100 B/vertex); a sorted-array remap would shrink it.

## Correctness

- 15 Blood unit tests (`blood test`), hand-verified small graphs.
- `bench/crosscheck.py`: NetworkX agreement on triangles, clustering,
  pagerank (rel err < 1e-5), components, kcore, degree, assortativity
  (rel err < 1e-6) on a 2,000-node BA graph.

## Comparison policy

Python/NetworkX comparisons live in `bench/` and are run against the same
fixture files. No superiority claims without a recorded run in this file.
