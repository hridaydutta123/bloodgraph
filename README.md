<div align="center">

<img src="docs/img/readme-hero.svg" alt="BloodGraph: understand huge networks in seconds" width="100%">

Find the influencers, communities and weak points in networks with millions of
connections. **83 commands in a single 1.9 MB file**, written in
[Blood](https://blood-lang.org), with nothing else to install.

[![CI](https://github.com/hridaydutta123/bloodgraph/actions/workflows/ci.yml/badge.svg)](https://github.com/hridaydutta123/bloodgraph/actions/workflows/ci.yml)
[![Release](https://img.shields.io/github/v/release/hridaydutta123/bloodgraph)](https://github.com/hridaydutta123/bloodgraph/releases)
[![License: MIT](https://img.shields.io/badge/license-MIT-red.svg)](LICENSE)
[![Tests](https://img.shields.io/badge/unit%20tests-115%2F115-brightgreen)](#correctness--validation)
[![Platform](https://img.shields.io/badge/platform-linux%20%7C%20macOS%20%7C%20Windows-lightgrey)](#installation)

[Installation](#installation) · [Quick start](#quick-start) · [Docs site](https://hridaydutta123.github.io/bloodgraph/) · [Commands](docs/COMMANDS.md) · [Figures](#figures-for-your-paper) · [Use cases](#what-people-use-it-for) · [Benchmarks](#benchmarks) · [Correctness](#correctness--validation) · [Contributing](#contributing)

</div>

---

## What it can do on one desktop PC

- **PageRank over 117 million connections in 0.7 seconds.** That is the Orkut social
  network, once loaded, on the CPU. The same graph does not fit on our 8 GB GPU.
- **Every connected group in that network in 23 milliseconds.**
- **Faster than five CPU libraries in every speed test**, and faster than an NVIDIA RTX 4060 in
  most. The GPU keeps the lead at PageRank and most betweenness runs. [All scores](#benchmarks)

### GPU-class speed, on a CPU

Time to analyze LiveJournal, a social network with 4 million people and 35 million
friendships. Shorter is better.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/img/readme-speed-dark.svg">
  <img src="docs/img/readme-speed-light.svg" alt="Bar charts of compute time on LiveJournal. BloodGraph is fastest in PageRank, components, k-core, triangles, Louvain and betweenness." width="100%">
</picture>

### From raw file to answer

PageRank on the same network, starting from a 500 MB text file: load it, analyze it, exit.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/img/readme-job-dark.svg">
  <img src="docs/img/readme-job-light.svg" alt="PageRank from a text file. BloodGraph takes 1.57 s and 0.9 GiB; the next fastest takes 6.60 s and 1.5 GiB." width="100%">
</picture>

<sub>Intel i7-14700, NVIDIA RTX 4060 8 GB. Each engine at its best thread count. cuGraph also uses
GPU memory, which is not shown.</sub>

### Figures for your paper

```python
import bloodgraph as bg

g = bg.read("lesmis.csv")
g.plot("network", "figure.pdf")
```

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/img/gallery/panel-dark.svg">
  <img src="docs/img/gallery/panel.svg" alt="Four figures of the Les Misérables network: communities, a betweenness ranking, the degree distribution and robustness." width="100%">
</picture>

18 kinds of figure as PDF or SVG, with no other package.
**[See the gallery](https://hridaydutta123.github.io/bloodgraph/gallery/)**

## Installation

```sh
pip install bloodgraph
```

This installs the Python package and the `bloodgraph` command, on Linux (x86-64, ARM64), macOS 15+
and Windows, with Python 3.8+. If pip says `externally-managed-environment` (Ubuntu 24.04, Debian 12),
use a virtual environment: `python3 -m venv env && env/bin/pip install bloodgraph`.

Without Python: download the Linux binary from
[Releases](https://github.com/hridaydutta123/bloodgraph/releases) (x86-64, glibc 2.34+), or build it
with the [Blood toolchain](https://blood-lang.org):

```sh
git clone https://github.com/hridaydutta123/bloodgraph
cd bloodgraph
blood build
sudo ln -sf "$PWD/bloodgraph" /usr/local/bin/bloodgraph
```

## Quick start

### Command line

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

### Python

```python
import networkx as nx
import bloodgraph as bg

g = bg.from_networkx(nx.karate_club_graph())   # or bg.read("edges.txt")
g.pagerank()        # {0: 0.0970, 1: 0.0529, ...}
g.communities()     # [{...}, {...}, ...]
```

More: [python/README.md](python/README.md)

## What's inside

**Centrality** — degree, PageRank (plain/weighted/personalized), HITS,
betweenness (sampled / exact / **weighted**), closeness (plain / weighted),
harmonic (plain / weighted), eigenvector, Katz, Burt's constraint
(structural holes), strength.

**Structure** — components, SCC, bipartite check + weighted one-mode projection, triangles, average neighbor degree, clustering (global/local/
weighted), k-core, k-truss, assortativity, reciprocity, dyad census, **triad census**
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
node-link JSON, weighted CSV — all importable **and** exportable.

**Generators** — Barabási–Albert (exact linear preferential attachment via
Fenwick tree), Erdős–Rényi, Watts–Strogatz, stochastic block model,
configuration model, complete, star, grid, random regular.

Every command on one page: **[docs/COMMANDS.md](docs/COMMANDS.md)**.

## What people use it for

Six questions people in six fields really ask, each answered on public data from start to
finish, and timed against the tool that field uses today. Where another tool wins, the page
says so.

<!-- usecases:start -->

| Field | The question | BloodGraph | Best of igraph / NetworkX |
|---|---|---:|---:|
| [Software](https://hridaydutta123.github.io/bloodgraph/usecases/supply-chain/) | What breaks if this package breaks, for all 59,414 | **0.95 s** | 0.23 s <sub>igraph</sub> |
| [Biology](https://hridaydutta123.github.io/bloodgraph/usecases/disease-genes/) | Rank candidate genes for 259 diseases | **19.1 s** | 56.4 s <sub>NetworkX</sub> |
| [Finance](https://hridaydutta123.github.io/bloodgraph/usecases/fraud/) | Queue the payments around known criminal ones | **1.24 s** | 2.74 s <sub>igraph</sub> |
| [Cities](https://hridaydutta123.github.io/bloodgraph/usecases/city-streets/) | Find the streets carrying through traffic | **1.77 s** | 110 s <sub>NetworkX</sub> |
| [Retail](https://hridaydutta123.github.io/bloodgraph/usecases/shop/) | Rank the products that connect the catalogue | **9.27 s** | 18.6 s <sub>igraph</sub> |
| [Web](https://hridaydutta123.github.io/bloodgraph/usecases/site-links/) | Rank every page of a 13-million-link site | **0.73 s** | 0.73 s <sub>igraph</sub> |

<!-- usecases:end -->

Each case also checks its answers against NetworkX or igraph, and prints the comparison.
**[All six use cases](https://hridaydutta123.github.io/bloodgraph/usecases/)**

## Benchmarks

BloodGraph runs on the CPU only. We compared it with CPU libraries and with NVIDIA's GPU libraries
on one desktop PC (Intel i7-14700, RTX 4060). See every result on the **[benchmarks site](https://hridaydutta123.github.io/bloodgraph/benchmarks/)**.

| Compared with | Test | BloodGraph faster | Level | Other faster |
|---|---|---:|---:|---:|
| [Five CPU libraries](#compared-with-cpu-libraries) | 6 analyses, 11 networks | **66** | – | 0 |
| [NVIDIA nx-cugraph](#compared-with-gpus) | NVIDIA's benchmark run by us: 4 networks, whole Python calls | **51** | 10 | 17 |
| [NVIDIA cuGraph](#compared-with-gpus) | The same 4 networks, calculation only | **24** | – | 17 |
| [NVIDIA cuGraph](#compared-with-gpus) | Our 10 networks, calculation only | **50** | – | 10 |

### Compared with CPU libraries

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/img/readme-cpu-dark.svg">
  <img src="docs/img/readme-cpu-light.svg" alt="Speedup grid by dataset and algorithm against the best CPU library." width="100%">
</picture>

- **Each library ran at its best** of 1, 8, 16 and 28 threads: NetworKit, graph-tool, igraph,
  rustworkx and NetworkX. With one thread each, BloodGraph won 59 of 60.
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

- **Our networks:** BloodGraph leads most at k-core and Louvain. cuGraph is faster at some triangle
  counts and PageRanks, and two results are within 5%. Only networks that fit in 8 GB of GPU memory
  count. With one CPU thread, cuGraph wins most tests.
- **NVIDIA's benchmark, whole Python calls:** both sides have the network in memory. BloodGraph leads at
  Louvain (up to 10×), k-core, connected components and reciprocity. nx-cugraph leads at
  k-truss, HITS, eigenvector and, on the two largest networks, PageRank. NVIDIA has ended nx-cugraph; cuGraph
  continues.
- **NVIDIA's networks, calculation only:** the GPU wins more on the two largest, 6 to 4 on cit-Patents
  and 7 to 3 on LiveJournal.
- **A larger GPU should do better.** The RTX 4060 is an entry-level card.

[All GPU results, wins and losses](https://hridaydutta123.github.io/bloodgraph/benchmarks/gpu/)

### Check the numbers

How we test: **[hardware, datasets and rules](https://hridaydutta123.github.io/bloodgraph/benchmarks/method/)**. Every table:
[bench/SCALE_RESULTS.md](bench/SCALE_RESULTS.md).
Raw data: [bench/results/](bench/results/).

```sh
python3 bench/scale_bench.py kernel --out results.jsonl net.bgraph
```

## Correctness & validation

We treat correctness as a release gate, not a hope:

- **Full audit** — every computing command compared with NetworkX, igraph, SciPy or
  the written-out definition on hundreds of random graphs (directed, weighted,
  disconnected, self-loops, repeated edges): 6,400+ comparisons, 0 mismatches
- **Real graphs** — cores, components, triangles, clustering, degrees and PageRank match
  igraph at every vertex on five networks of up to 4.3M edges
- **Published answers** — the Karate Club network's known results are checked before every release
- **115 unit tests**, and the full gate in CI on every push

[What is checked, and how](https://hridaydutta123.github.io/bloodgraph/correctness/)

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
  same seed, same answer. `--deterministic` makes every command's output
  identical on every run, with any number of threads.
- **CLI-native**: `table | csv | tsv | json | jsonl` on stdout, diagnostics
  on stderr, distinct exit codes — composes with `jq`, `awk`, and cron.

## Contributing

From 1.0 on, your scripts keep working: **[what stays the same](https://hridaydutta123.github.io/bloodgraph/reference/stability/)**.
How we got here: [the road to 1.0](ROADMAP.md).

Issues and pull requests are welcome — bug reports with a repro command are
especially useful. Keep in mind:

```sh
scripts/bt.sh blood test          # unit tests (wraps a known flaky compiler query)
python3 bench/crosscheck.py       # correctness gate
python3 bench/karate_check.py     # acceptance gate
python3 bench/verify.py           # full audit
python3 bench/pagerank_stress.py  # PageRank under load
```

The pinned Blood 0.0.23 compiler has a flaky query trap — `scripts/*.sh`
retry around it, and CI does the same.

## License

[MIT](LICENSE) © 2026 BloodGraph contributors
