# Examples gallery

Pictures first — every figure here is produced by the commands shown,
from the repo fixtures.

## Karate Club — interactive viewer default vs publication SVG

The 34-vertex Zachary Karate Club graph, rendered with the built-in SVG
renderer:

![Karate Club render](img/karate.svg)

Community coloring (Okabe–Ito palette, Louvain partition):

![Karate Club communities](img/karate_render.png)

## The full Cytoscape pipeline

BloodGraph's node-link JSON export loading into Cytoscape.js:

![Karate in Cytoscape](img/karate_cytoscape.png)

```console
$ bloodgraph export karate.bgraph -o karate.json
```

## Degree distribution — publication figure

Barabási–Albert (n=200, m=2), the two-panel P(k) + log-log CCDF figure:

![Degree distribution](img/degree_distribution.png)

```console
$ bloodgraph degree-distribution ba.bgraph --svg -o dist.svg
$ bloodgraph powerlaw-fit ba.bgraph
```

## Benchmark summary

![Benchmark](img/benchmark.png)

Full tables and methodology: [Benchmarks](benchmarks.md).

## Runnable scripts

The repo ships two runnable tours (`examples/`):

- `examples/quickstart.sh` — the 100k-node end-to-end tour
  ([tutorial version](tutorials/quickstart.md))
- `examples/weighted_analysis.sh` — weighted-network workflow
  ([tutorial version](tutorials/weighted.md))
