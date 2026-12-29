# Benchmarks

All numbers are measured, recorded, and reproducible. The harnesses live
in `bench/`, and every release re-runs the correctness gates. We publish
what we measured, including the unflattering rows.

## Large graphs, seven engines

Across five graphs of 2M to 117M edges and six algorithms:

- **Fastest CPU engine in 29 of 30 tests**, each library at its best thread
  count, and in 21 of 24 with one thread each.
- **Faster than cuGraph on an RTX 4060 in 23 of 24** tests where the graph fits
  in 8 GB of GPU memory. PageRank on LiveJournal is close to a tie (0.65 s
  against 0.68 s).
- **Where it loses:** NetworKit wins k-core and cuGraph wins PageRank on
  Barabási–Albert 1M. With one thread, graph-tool and NetworKit win PageRank,
  rustworkx wins triangles and NetworKit wins Louvain, all on the grid.
- **Community quality:** NetworKit's Louvain is slower but reaches slightly higher
  modularity at 28 threads on four of the five graphs; on Barabási–Albert the
  two are level.
- bloodgraph was tuned on these graphs; the libraries were run as released.

### com-LiveJournal: 4M vertices, 35M edges, 28 threads

Compute time with the graph in memory. igraph is single-threaded.

| Algorithm (seconds) | bloodgraph | NetworKit | graph-tool | igraph | cuGraph, RTX 4060 |
|---|---:|---:|---:|---:|---:|
| PageRank | **0.65** | 7.79 | 4.91 | 14.9 | 0.68 |
| Components | **0.045** | 0.70 | 1.08 | 1.45 | 0.074 |
| k-core | **0.22** | 0.33 | 1.73 | 2.62 | 0.69 |
| Triangles | **0.35** | 2.57 | 4.37 | 5.32 | 0.66 |
| Louvain (modularity) | **2.81** (0.756) | 8.50 (0.764) | n/a | 232 (0.755) | 22.0 (0.753) |
| Betweenness, 16 sources | **1.25** | 12.8 | 12.4 | 29.8 | 1.94 |

### Whole jobs on the same graph

One cold process: startup, parsing the 500 MB edge list, analysis, exit.

| Text file in, answer out | bloodgraph | graph-tool | cuGraph | NetworKit | igraph |
|---|---:|---:|---:|---:|---:|
| PageRank | **1.9 s / 0.9 GiB** | 7.9 s / 1.9 GiB | 6.6 s / 1.5 GiB | 19.0 s / 1.8 GiB | 25.3 s / 6.6 GiB |
| Components | **1.3 s / 0.9 GiB** | 3.9 s / 1.9 GiB | 5.4 s / 1.4 GiB | 11.3 s / 1.8 GiB | 11.8 s / 6.6 GiB |
| Triangles | **1.6 s / 0.9 GiB** | 7.1 s / 6.5 GiB | 6.0 s / 1.4 GiB | 15.3 s / 2.4 GiB | 15.9 s / 6.6 GiB |

All graphs, single-thread tables, the method and its caveats are in
[SCALE_RESULTS.md](https://github.com/hridaydutta123/bloodgraph/blob/master/bench/SCALE_RESULTS.md).

## Correction, 2026-12-29

Earlier versions of this page claimed two things that were wrong:

- A "pagerank + Louvain" job at 0.54 s against 25.4 s for igraph and 257.5 s for
  NetworkX. bloodgraph ran label propagation in that job, not Louvain, and its
  partition had modularity near zero. The comparison has been withdrawn.
- "BloodGraph leads every measured workload", next to a table in which igraph was
  faster on triangles, k-core and components.

Louvain itself also stopped after its first level and is now a full multi-level
implementation with refinement.

## Reproduce it

```console
$ python3 bench/scale_bench.py kernel --out results.jsonl net.bgraph   # large graphs, 7 engines
$ python3 bench/compare_networkx.py        # small head-to-head
$ python3 bench/cytoscape_bench.py         # layout rendering
$ python3 bench/crosscheck.py              # correctness gates (below)
```

Full recorded history, including per-release optimization pass results,
lives in [`bench/RESULTS.md`](https://github.com/hridaydutta123/bloodgraph/blob/master/bench/RESULTS.md)
and [`bench/FULL_RESULTS.md`](https://github.com/hridaydutta123/bloodgraph/blob/master/bench/FULL_RESULTS.md).
