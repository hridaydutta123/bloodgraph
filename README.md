# BloodGraph

**BloodGraph** turns a laptop into a network-science workhorse. One 867 KB
static binary, no runtime, no dependencies that ingests million-edge
networks in seconds and runs 40+ validated algorithms (centrality, communities,
flows, link prediction) in milliseconds, using megabytes instead of gigabytes.
Written in [Blood](https://blood-lang.org).

## Install

```sh
cd bloodgraph
blood build            # requires the Blood toolchain (blood-lang.org)
sudo ln -sf "$PWD/bloodgraph" /usr/local/bin/bloodgraph
sudo ln -sf "$PWD/bloodgraph" /usr/local/bin/bgraph
```

(The spec's `bg` alias is not used: `bg` is the bash job-control builtin.)

## Quick start

```sh
bloodgraph doctor
bloodgraph generate --model barabasi-albert --nodes 1000000 --m 5 --seed 42 -o net.bgraph
bloodgraph info net.bgraph
bloodgraph pagerank net.bgraph --top 20
bloodgraph stats net.bgraph --format csv
```

Declarative batch pipelines:

```toml
# experiment.toml
graph = "net.bgraph"
format = "json"
top = 10
threads = 1
algorithms = ["degree", "pagerank", "kcore", "components"]
```

```sh
bloodgraph run experiment.toml     # graph loaded once, algorithms batched
bloodgraph convert network.graphml -o network.bgraph
```

## Commands

`doctor` · `import` (weighted) · `convert` (GraphML) · `info` · `stats` ·
`degree --centrality` · `pagerank` · `hits` · `betweenness` · `closeness` ·
`harmonic` · `eigenvector` · `communities` (label-prop + Louvain) ·
`components` · `scc` · `triangles` · `clustering [--local]` · `kcore` ·
`shortest-path` · `dijkstra` (weighted) · `mst` (Prim) · `max-flow` ·
`diameter` · `articulation` · `bridges` · `reciprocity` · `assortativity` ·
`link-score` (Jaccard / Adamic-Adar / resource allocation / PA) · `robustness` ·
`filter` · `sample` · `generate` (BA, ER, Watts–Strogatz, complete, star,
grid) · `analyze` · `run` · `benchmark` · `plan`

See `bloodgraph --help` for every flag.

## Input / output

- Ingestion: text edge lists (`src,dst` per line; also space-separated;
  `#` comments; stdin via `-`), with `--directed`.
- Native storage: `.bgraph` v1 — 24-byte header, `(n+1)×u64` CSR offsets,
  `m×u32` arc targets, optional label blob. Zero overhead over raw CSR.
- Results: `table | csv | tsv | json | jsonl` on stdout; diagnostics on
  stderr. Exit codes distinguish usage (2), data (1) and unimplemented (3)
  errors.

## Scope

CLI only by design for this release: no GUI, rendering, servers, REST,
bindings or GPU. Python is used exclusively as an independent correctness
reference and benchmark driver (`bench/`), never in production paths.
Modular boundaries (`graph` / `import` / `algos` / `generate` / `out`) keep
a future graphical front-end possible without touching the engine.

## Visualizations from the CLI

![Karate Club — interactive self-contained viewer](docs/karate_cytoscape.png)

```sh
bloodgraph visualize net.bgraph -o net.html        # self-contained interactive viewer
bloodgraph visualize net.bgraph --svg -o net.svg   # static SVG, force-directed
```

Interactive HTML: Blood-computed Fruchterman–Reingold force-directed layout, node size = degree,
color = Louvain community, dark theme, hover labels. (Above: the Zachary
Karate Club, generated with `bloodgraph visualize bench/fixtures/karate.csv
...` — fixture in `bench/fixtures/`.)

Every pixel is generated in Blood — **no external JavaScript, works fully
offline**. Interactive HTML: Blood-computed Fruchterman–Reingold layout,
node size = degree, color = Louvain community, dark theme, wheel-zoom and
drag-pan. Static SVG: same layout, top-degree labels. Large graphs (>5k
vertices) automatically use a circular fallback layout.

## Examples

Ready-to-run tutorials in [`examples/`](examples/):
- `examples/quickstart.sh` — generate 100k-node network, metrics, communities, visualization, NetworkX export
- `examples/weighted_analysis.sh` — weighted import, weight-aware PageRank, weighted Dijkstra, min-cut

## Benchmarks (quick check)

Barabási–Albert, 20,000 vertices / 400,000 arcs — best of 3, cold start
(~3 ms process launch included for BloodGraph). AMD EPYC 4 vCPU, 7.8 GiB.

| Workload | BloodGraph | NetworkX 3.7 | igraph 1.0.0 |
|---|---:|---:|---:|
| import csv | **0.040 s** | 0.280 s | 0.056 s |
| pagerank | **<0.005 s** | 0.204 s | 0.024 s |
| triangles | **0.012 s** | 0.276 s | <0.005 s |
| k-core | **<0.005 s** | 0.248 s | <0.005 s |
| components | **<0.005 s** | 0.024 s | <0.001 s |
| batch: 6 algos, one load | **0.043 s** | 3.717 s | — |

**Memory (peak RSS, same fixture):** BloodGraph **5.7 MiB** — NetworkX
168.6 MiB (30×) — igraph 74.1 MiB (13×).

**Scale — 1M vertices / 10M arcs, single thread:**

| Workload | Wall | Peak RSS |
|---|---:|---:|
| generate (BA/ER/WS/complete/star/grid/regular) | 3.12 s | 101 MiB |
| load + pagerank | 1.13 s | 93 MiB |
| load + k-core | 0.82 s | 94 MiB |
| load + triangles | 3.61 s | 94 MiB |
| load + components | 0.32 s | 94 MiB |

**Footprint:** 867 KB static binary (zero dependencies) • 48.0 MB `.bgraph`
for 1M nodes/10M arcs (zero overhead over raw CSR).

Reproduce: `python3 bench/compare_networkx.py` (head-to-head) and
`python3 bench/full_compare.py` (all aspects). Full history:
`bench/RESULTS.md` + `bench/FULL_RESULTS.md`. No performance claim without
a recorded run.

## Correctness & validation

- `scripts/bt.sh blood test` — 51 hand-verified unit tests.
  (`bt.sh` retries around a known flaky Blood 0.0.23 compiler query bug.)
- `python3 bench/crosscheck.py` — NetworkX cross-validation of 9 algorithm
  families (needs `networkx`, `scipy`).
- `python3 bench/karate_check.py` — canonical Karate Club acceptance test,
  every command validated against NetworkX AND igraph.

## Status

P0–P10 implemented (toolchain, storage, CLI, algorithms, optimization,
parallel paths, batch pipelines). Known limitations in `CHANGELOG.md`:
the pinned Blood 0.0.23 compiler has a flaky query bug (retried in CI),
`--threads` is validated but not yet faster at 1M scale, and out-of-core
execution is planned for the next release.
