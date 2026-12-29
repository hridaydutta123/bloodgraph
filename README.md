<div align="center">

<img src="docs/logo.svg" alt="BloodGraph" width="440">

**Network science at wire speed.**
A CLI-first graph analytics engine written in [Blood](https://blood-lang.org) —
40+ algorithms, publication-grade figures, and a single 867 KB binary with
zero dependencies.

[![CI](https://github.com/hridaydutta123/bloodgraph/actions/workflows/ci.yml/badge.svg)](https://github.com/hridaydutta123/bloodgraph/actions/workflows/ci.yml)
[![Release](https://img.shields.io/github/v/release/hridaydutta123/bloodgraph)](https://github.com/hridaydutta123/bloodgraph/releases)
[![License: MIT](https://img.shields.io/badge/license-MIT-red.svg)](LICENSE)
[![Tests](https://img.shields.io/badge/unit%20tests-87%2F87-brightgreen)](#correctness--validation)
[![Platform](https://img.shields.io/badge/platform-linux%20%7C%20single%20binary-lightgrey)](#installation)

[Quick start](#quick-start) · [Installation](#installation) · [Docs site](https://hridaydutta123.github.io/bloodgraph/) · [Commands](docs/COMMANDS.md) · [Benchmarks](#benchmarks) · [Visualization](#visualization) · [Correctness](#correctness--validation) · [Contributing](#contributing)

</div>

---

## Why BloodGraph?

NetworkX needs a Python process, a 170 MB heap, and a second of startup to
page-rank a graph you already have on disk. **BloodGraph does it in
milliseconds** — the whole engine is one self-contained binary that streams your
edges, computes in CSR layout, and writes machine-readable output any
script can consume.

| | BloodGraph | NetworkX 3.7 | igraph 1.0 |
|---|---|---|---|
| Pagerank (400k arcs) | **< 5 ms** | 204 ms | 24 ms |
| Peak memory, same job | **5.7 MiB** | 168.6 MiB | 74.1 MiB |
| Cold start | **~3 ms** | ~200 ms | ~40 ms |
| 1M-node pipeline | **single 867 KB binary** | Python + NumPy + SciPy | shared library + bindings |

*Best of 3, cold start, AMD EPYC 4 vCPU — full methodology in
[bench/](bench/). Every claim is reproducible; no number in this README is
untested.*

## Quick start

```console
$ bloodgraph generate --model barabasi-albert --nodes 10000 --m 3 --seed 42 -o net.bgraph
generated: n=10000 m=59988 in 0 ms -> net.bgraph

$ bloodgraph pagerank net.bgraph --top 3
vertex  pagerank
------  ---------------------
0       0.003658
2       0.003320
1       0.003148

$ bloodgraph triangles net.bgraph        # whole graph, one load
metric     value
---------  -----
triangles  517
real      0m0.009s

$ bloodgraph visualize net.bgraph -o net.html   # self-contained interactive viewer
```

Declarative batch pipelines load the graph **once** and run many algorithms:

```toml
# experiment.toml
graph = "net.bgraph"
format = "json"
algorithms = ["degree", "pagerank", "kcore", "components"]
```

```console
$ bloodgraph run experiment.toml
pipeline complete in 12 ms (graph loaded once)
```

## Installation

```sh
git clone https://github.com/hridaydutta123/bloodgraph
cd bloodgraph
blood build                                  # requires the Blood toolchain (blood-lang.org)
sudo ln -sf "$PWD/bloodgraph" /usr/local/bin/bloodgraph
sudo ln -sf "$PWD/bloodgraph" /usr/local/bin/bgraph
```

That's it — one self-contained binary: no interpreter, no packages, no
virtual environment. (The release binary links glibc; anywhere that's a
problem, build from source above.) CI builds and smoke-tests the binary on every commit.

## What's inside

**Centrality** — degree, PageRank (plain/weighted/parallel), HITS,
betweenness (sampled / exact / **weighted**), closeness (plain / weighted),
harmonic (plain / weighted), eigenvector, Katz, Burt's constraint
(structural holes), strength.

**Structure** — components, SCC, bipartite check + weighted one-mode projection, triangles, bipartite check, average neighbor degree, clustering (global/local/
weighted), k-core, assortativity, reciprocity, dyad census, **triad census**
(all 16 Davis–Leinhardt types), rich-club, radius/center/periphery/Wiener, degree distribution (+ power-law
fit), efficiency, small-world σ, spectral radius, diameter, eccentricity,
articulation points, bridges, MST, max-flow.

**Communities** — Louvain + label propagation + greedy modularity (CNM),
per-community conductance,
coverage, modularity (global and per-community), `--membership` partition
export.

**Structure search** — greedy coloring, maximal independent set, maximal
matching, 2-approx vertex cover, link prediction (Jaccard, Adamic–Adar,
resource allocation, PA), robustness curves.

**I/O** — text edge lists (streamed, header rows auto-skipped), GraphML, Pajek `.net`, Graphviz DOT,
node-link JSON, weighted CSV — all importable **and** exportable, with
roundtrips verified against NetworkX in the acceptance harness.

**Generators** — Barabási–Albert (exact linear preferential attachment via
Fenwick tree), Erdős–Rényi, Watts–Strogatz, stochastic block model,
configuration model, complete, star, grid, random regular. All seeded and
deterministic.

Full documentation site — guides, tutorials, gallery, benchmarks:
**https://hridaydutta123.github.io/bloodgraph/** · one-page reference:
**[docs/COMMANDS.md](docs/COMMANDS.md)**.

## Visualization

Publication-grade output straight from the CLI — force-directed layout,
Okabe–Ito colorblind-safe community palette, curved edges:

```console
$ bloodgraph import karate.csv -o karate.bgraph
$ bloodgraph visualize karate.bgraph --svg -o karate.svg    # static, for papers
$ bloodgraph visualize karate.bgraph -o karate.html         # interactive, pan/zoom
$ bloodgraph degree-distribution karate.bgraph --svg -o dist.svg
```

| Zachary Karate Club | Degree distribution (BA, n=5000) |
|---|---|
| ![Karate Club visualization](docs/karate_render.png) | ![Degree distribution figure](docs/degree_distribution.png) |

Every pixel is computed and drawn in Blood — no external JavaScript, works
fully offline, drops straight into a paper or a slide deck.

## Benchmarks

![BloodGraph vs NetworkX vs igraph](docs/benchmark.png)

**Scale — 1M vertices / 10M arcs, single thread:**

| Workload | Wall | Peak RSS |
|---|---:|---:|
| generate (BA/ER/WS/SBM/…) | 3.12 s | 101 MiB |
| load + pagerank | 1.13 s | 93 MiB |
| load + k-core | 0.82 s | 94 MiB |
| load + components | 0.32 s | 94 MiB |

**Whole jobs, cold process** (2026-12-29, see [docs/benchmarks.md](docs/benchmarks.md)):

| Job | bloodgraph | python-igraph | NetworkX |
|---|---:|---:|---:|
| cold start | **~3 ms** | 0.66 s | 0.25 s |
| import 1M-edge CSV | **0.55 s / 29 MiB** | 1.00 s / 265 MiB | 3.41 s / 352 MiB |
| top-5 pagerank + Louvain + export @ BA 100k | **0.54 s / 101 MiB** | 25.4 s | 257.5 s |
| pagerank @ 1M vertices / 10M arcs | **0.52 s / 94 MiB** | 4.26 s / 1009 MiB | 31.5 s / 2740 MiB |

**Footprint:** 867 KB static binary · 48 MB on disk for 1M nodes / 10M arcs
(zero overhead over raw CSR) · ~3 ms process launch.

Reproduce everything: `python3 bench/job_bench.py` (whole-job), 
`python3 bench/compare_networkx.py` (head-to-head),
`python3 bench/full_compare.py` (all aspects), `python3 bench/cytoscape_bench.py`
(layout). Recorded history in `bench/RESULTS.md`, `bench/FULL_RESULTS.md`,
`bench/LAYOUT_RESULTS.md`.

## Correctness & validation

We treat correctness as a release gate, not a hope:

- **87 unit tests** with hand-verified answers — `scripts/bt.sh blood test`
- **NetworkX crosscheck** — 9 algorithm families, triad census (exact on all
  16 types), weighted betweenness (2.8e-14), SBM block recovery, greedy
  modularity (Karate Q exact to 1e-9), and
  property checks for coloring / independent set / matching / vertex cover
- **Karate Club acceptance** — every command validated against NetworkX
  *and* igraph against literature values (triangles = 45, diameter = 5,
  k-core = 4), plus lossless export→reimport roundtrips
- **CI** runs the full gate on every push

`python3 bench/crosscheck.py` · `python3 bench/karate_check.py`

## Examples

Ready-to-run tutorials in [`examples/`](examples/):

- [`examples/quickstart.sh`](examples/quickstart.sh) — generate a 100k-node
  network, compute metrics, detect communities, render a visualization,
  export to NetworkX
- [`examples/weighted_analysis.sh`](examples/weighted_analysis.sh) — weighted
  ingestion, weight-aware PageRank, weighted Dijkstra, min-cut

## Design notes

- **CSR all the way down**: `u32` targets + `u64` offsets; the `.bgraph`
  format *is* the memory image, so loading is one read.
- **Streaming ingestion**: text never fully resident — a 10 GB edge list
  imports in a ~1 MiB buffer with a two-pass CSR build.
- **Determinism**: every generator and sampled algorithm takes `--seed`;
  same seed, same answer, on any machine.
- **CLI-native**: `table | csv | tsv | json | jsonl` on stdout, diagnostics
  on stderr, distinct exit codes — composes with `jq`, `awk`, and cron.

## Contributing

Issues and pull requests are welcome — bug reports with a repro command are
especially useful. Keep in mind:

```sh
scripts/bt.sh blood test          # unit tests (wraps a known flaky compiler query)
python3 bench/crosscheck.py       # correctness gate
python3 bench/karate_check.py     # acceptance gate
```

The pinned Blood 0.0.23 compiler has a flaky query trap — `scripts/*.sh`
retry around it, and CI does the same.

## License

[MIT](LICENSE) © 2026 BloodGraph contributors
