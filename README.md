<div align="center">

<img src="docs/img/readme-hero.svg" alt="BloodGraph: understand huge networks in seconds" width="100%">

Find the influencers, communities and weak points in networks with millions of
connections. **82 commands in a single 1.4 MB file**, written in
[Blood](https://blood-lang.org), with nothing else to install.

[![CI](https://github.com/hridaydutta123/bloodgraph/actions/workflows/ci.yml/badge.svg)](https://github.com/hridaydutta123/bloodgraph/actions/workflows/ci.yml)
[![Release](https://img.shields.io/github/v/release/hridaydutta123/bloodgraph)](https://github.com/hridaydutta123/bloodgraph/releases)
[![License: MIT](https://img.shields.io/badge/license-MIT-red.svg)](LICENSE)
[![Tests](https://img.shields.io/badge/unit%20tests-112%2F112-brightgreen)](#correctness--validation)
[![Platform](https://img.shields.io/badge/platform-linux%20%7C%20macOS%20%7C%20Windows-lightgrey)](#installation)

[Quick start](#quick-start) · [Installation](#installation) · [Docs site](https://hridaydutta123.github.io/bloodgraph/) · [Commands](docs/COMMANDS.md) · [Benchmarks](#benchmarks) · [Visualization](#visualization) · [Correctness](#correctness--validation) · [Contributing](#contributing)

</div>

---

## What it can do on one desktop PC

- **PageRank over 117 million connections in 0.7 seconds.** That is the Orkut social
  network, once loaded, on the CPU. The same graph does not fit on our 8 GB GPU.
- **Every connected group in that network in 23 milliseconds.**
- **Go from a 500 MB text file to an answer in under 2 seconds**, using 0.9 GiB of
  memory.
- **Win all 66 speed tests against five CPU libraries** across 11 networks (two are
  near-ties), and 48 of 60 against NVIDIA cuGraph on an RTX 4060.
- **Beat the GPU in 46 of 70 tests of NVIDIA's own benchmark**, with 8 level. The GPU
  [keeps the lead](#compared-with-gpus) at PageRank and most betweenness runs.

### GPU-class speed, on a CPU

Time to analyze LiveJournal, a social network with 4 million people and 35 million
friendships. Shorter is better.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/img/readme-speed-dark.svg">
  <img src="docs/img/readme-speed-light.svg" alt="Bar charts of compute time on LiveJournal. BloodGraph is fastest in PageRank, components, k-core, triangles, Louvain and betweenness." width="100%">
</picture>

### From raw file to answer

PageRank on the same network, starting from a text file: load it, analyze it, exit.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/img/readme-job-dark.svg">
  <img src="docs/img/readme-job-light.svg" alt="PageRank from a text file. BloodGraph takes 1.57 s and 0.9 GiB; the next fastest takes 6.60 s and 1.5 GiB." width="100%">
</picture>

<sub>Intel i7-14700, NVIDIA RTX 4060 8 GB. Each engine at its best thread count. cuGraph also uses
GPU memory, which is not shown. [Interactive results](https://hridaydutta123.github.io/bloodgraph/benchmarks/) ·
[wins and losses](#benchmarks)</sub>

### Figures for your paper

```python
g = bg.read("lesmis.csv")
g.plot("network", "figure.pdf")
```

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/img/gallery/panel-dark.svg">
  <img src="docs/img/gallery/panel.svg" alt="Four figures of the Les Misérables network: communities, a betweenness ranking, the degree distribution and robustness." width="100%">
</picture>

18 kinds of figure as PDF or SVG, with no other package.
**[See the gallery](https://hridaydutta123.github.io/bloodgraph/gallery/)**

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
virtual environment. (The release binary needs Linux x86-64 with glibc 2.34+; elsewhere,
use `pip install bloodgraph`.) CI builds and smoke-tests the binary on every commit.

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

BloodGraph runs on the CPU only. We compared it with CPU libraries and with NVIDIA's GPU libraries
on one desktop PC (Intel i7-14700, RTX 4060). See every result on the **[benchmarks site](https://hridaydutta123.github.io/bloodgraph/benchmarks/)**.

| Compared with | Test | BloodGraph faster | Level | Other faster |
|---|---|---:|---:|---:|
| [Five CPU libraries](#compared-with-cpu-libraries) | 6 analyses, 11 networks | **66** | – | 0 |
| [NVIDIA nx-cugraph](#compared-with-gpus) | NVIDIA's benchmark run by us: 4 networks, whole Python calls | **46** | 8 | 16 |
| [NVIDIA cuGraph](#compared-with-gpus) | The same 4 networks, calculation only | **23** | – | 14 |
| [NVIDIA cuGraph](#compared-with-gpus) | Our 10 networks, calculation only | **48** | – | 12 |

### Compared with CPU libraries

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/img/readme-cpu-dark.svg">
  <img src="docs/img/readme-cpu-light.svg" alt="Speedup grid by dataset and algorithm against the best CPU library." width="100%">
</picture>

- **Fastest in all 66 tests** against NetworKit, graph-tool, igraph, rustworkx and NetworkX, each
  library at its best of 1, 8, 16 and 28 threads, and in 60 of 60 with one thread each.
- **Too close to call:** NetworKit is within 5% at k-core on Amazon and Barabási–Albert.
- **It held up on networks it had not seen.** Six of the 11 were added after the code was
  frozen. That first run won 33 of 36. We then sped up PageRank, k-core and components, partly
  using those six, and the results here come from that version.
- **Community quality** is level with NetworKit: mean modularity is slightly higher
  on LiveJournal and the grid, and about 0.001 lower on YouTube and Barabási–Albert.

[All CPU results](https://hridaydutta123.github.io/bloodgraph/benchmarks/cpu/)

### Compared with GPUs

No GPU? You can match one, and often beat it. Our networks, calculation only:

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/img/readme-gpu-dark.svg">
  <img src="docs/img/readme-gpu-light.svg" alt="Speedup grid by dataset and algorithm against cuGraph on an RTX 4060." width="100%">
</picture>

- **cuGraph, NVIDIA's GPU library: BloodGraph is faster in 48 of 60 tests** where the network fits in
  8 GB of GPU memory. It leads most at k-core and Louvain. cuGraph is faster at some triangle
  counts and PageRanks, and four results are within 5%. With one CPU thread, cuGraph wins most tests.
- **NVIDIA's own benchmark, whole Python calls: BloodGraph is faster in 46 of 70 tests**, the GPU in 16,
  and 8 are level. Both sides have the network in memory. BloodGraph leads at Louvain (up to 10×),
  k-core, connected components and reciprocity. nx-cugraph leads at PageRank, HITS and eigenvector on
  the three larger networks where it finished. NVIDIA has ended nx-cugraph; cuGraph continues.
- **The same networks, calculation only: 23 to 14.** The GPU wins more of these on the two largest
  networks: 5 to 4 on cit-Patents and 6 to 3 on LiveJournal.
- **A larger GPU should do better.** The RTX 4060 is an entry-level card.

[All GPU results, wins and losses](https://hridaydutta123.github.io/bloodgraph/benchmarks/gpu/)

### Exact times

<details>
<summary><b>Exact times on LiveJournal</b></summary>

| Algorithm (seconds) | bloodgraph | NetworKit | graph-tool | igraph | cuGraph, RTX 4060 |
|---|---:|---:|---:|---:|---:|
| PageRank | **0.29** | 7.79 | 4.91 | 14.9 | 0.68 (0.28 in 32-bit, error 1.1e-7) |
| Components | **0.022** | 0.23 | 1.07 | 1.45 | 0.045 |
| k-core | **0.12** | 0.33 | 1.72 | 2.62 | 0.53 |
| Triangles | **0.33** | 2.57 | 4.37 | 5.32 | 0.39 |
| Louvain (modularity) | **1.76** (0.766) | 8.50 (0.764) | n/a | 232 (0.755) | 16.1 (0.753) |
| Betweenness, 16 sources | **1.24** | 12.8 | 12.2 | 29.8 | 1.80 |

Whole jobs on LiveJournal, cold process, including parsing the 500 MB text file:

| Text file in, answer out | bloodgraph | graph-tool | cuGraph | NetworKit | igraph |
|---|---:|---:|---:|---:|---:|
| PageRank | **1.6 s / 0.9 GiB** | 7.9 s / 1.9 GiB | 6.6 s / 1.5 GiB | 19.0 s / 1.8 GiB | 25.3 s / 6.6 GiB |
| Components | **1.3 s / 0.9 GiB** | 3.9 s / 1.9 GiB | 5.4 s / 1.4 GiB | 11.3 s / 1.8 GiB | 11.8 s / 6.6 GiB |
| Triangles | **1.6 s / 0.9 GiB** | 7.1 s / 6.5 GiB | 6.0 s / 1.4 GiB | 15.3 s / 2.4 GiB | 15.9 s / 6.6 GiB |

</details>

How we test: **[hardware, datasets and rules](https://hridaydutta123.github.io/bloodgraph/benchmarks/method/)**. Every table:
[bench/SCALE_RESULTS.md](bench/SCALE_RESULTS.md).
Raw data: [bench/results/](bench/results/). Component, core and triangle counts are
checked to be identical across engines, and PageRank against a reference.

```sh
python3 bench/scale_bench.py kernel --out results.jsonl net.bgraph
```

## Python

```sh
pip install bloodgraph
```

```python
import networkx as nx
import bloodgraph as bg

g = bg.from_networkx(nx.karate_club_graph())   # or bg.read("edges.txt")
g.pagerank()        # {0: 0.0970, 1: 0.0529, ...}
g.communities()     # [{...}, {...}, ...]
```

Linux (x86-64, ARM64), macOS 15+ and Windows, Python 3.8+, no dependencies. If pip says
`externally-managed-environment` (Ubuntu 24.04, Debian 12), install it in a virtual environment:
`python3 -m venv env && env/bin/pip install bloodgraph`. Details: [python/README.md](python/README.md).

## Correctness & validation

We treat correctness as a release gate, not a hope:

- **Full audit** — every computing command compared with NetworkX, igraph, SciPy or
  the written-out definition on hundreds of random graphs (directed, weighted,
  disconnected, self-loops, repeated edges): 6,400+ comparisons, 0 mismatches
- **Real graphs** — cores, components, triangles, clustering, degrees and PageRank match
  igraph at every vertex on five networks of up to 4.3M edges
- **112 unit tests** — `scripts/bt.sh blood test`
- **NetworkX crosscheck** — 9 algorithm families, triad census (exact on all
  16 types), weighted betweenness (2.8e-14), SBM block recovery, greedy
  modularity (Karate Q exact to 1e-9), and
  property checks for coloring / independent set / matching / vertex cover
- **Karate Club acceptance** — every command validated against NetworkX
  *and* igraph against literature values (triangles = 45, diameter = 5,
  k-core = 4), plus lossless export→reimport roundtrips
- **CI** runs the full gate on every push

`python3 bench/verify.py` · `python3 bench/pagerank_stress.py` · `python3 bench/crosscheck.py` · `python3 bench/karate_check.py`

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
  same seed, same answer. (Community detection with several threads varies
  slightly between runs.)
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
