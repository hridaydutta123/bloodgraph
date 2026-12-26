# BloodGraph benchmark baseline (v0.1.0, 2026-12-26)

Machine: instabox sandbox, AMD EPYC, 4 vCPU, 7.8 GiB RAM, Debian 13.
Engine: single-threaded, Blood 0.0.23 (native, release build).
Method: `/usr/bin/time -v` peak RSS and wall clock; graph from
`bloodgraph generate --model barabasi-albert --nodes 1000000 --m 5 --seed 42`,
persisted to `.bgraph` (cold start each run: load included in timings).

## Graph: 1,000,000 vertices / 9,999,970 arcs (undirected BA)

| workload                  | wall    | peak RSS  |
|---------------------------|---------|-----------|
| generate (in-memory)      | 1.29 s  | 158 MiB   |
| load + pagerank           | 0.67 s  | 95 MiB    |
| load + kcore              | 0.44 s  | 95 MiB    |
| load + triangles          | 2.57 s  | 95 MiB    |

## Storage

- `.bgraph` for the graph above: **47,999,920 bytes = 48.0 MB**
  = 24 B header + (n+1)×8 offsets + m×4 targets — no overhead beyond raw CSR.
- Executable: **404 KB** stripped.

## Known hotspots (P5 targets)

1. BA generator's edge bank (2×arcs×8 B) dominates generation RSS (158 MiB);
   a degree-weighted alias table would drop it to ~arcs×4 B.
2. Triangles at 2.57 s — mark array is u64; neighbor iteration could use
   the oriented-edge sub-range instead of full re-scan.
3. Import holds the full text in memory; stream in 1 MiB chunks.

## Correctness

- 15 Blood unit tests (`blood test`), hand-verified small graphs.
- `bench/crosscheck.py`: NetworkX agreement on triangles, clustering,
  pagerank (rel err < 1e-5), components, kcore, degree, assortativity
  (rel err < 1e-6) on a 2,000-node BA graph.

## Comparison policy

Python/NetworkX comparisons live in `bench/` and are run against the same
fixture files. No superiority claims without a recorded run in this file.
