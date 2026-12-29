---
title: BloodGraph
template: home.html
description: "Network science from the terminal: one self-contained binary, zero dependencies."
hide:
  - navigation
  - toc
  - footer
---

<div class="stats">
<div class="stat"><span class="n">82</span><span class="l">commands</span></div>
<div class="stat"><span class="n">30/30</span><span class="l">fastest CPU engine</span></div>
<div class="stat"><span class="n">117M</span><span class="l">edges, largest test</span></div>
<div class="stat"><span class="n">100</span><span class="l">unit tests</span></div>
<div class="stat"><span class="n">0</span><span class="l">dependencies</span></div>
</div>

## Measured, not promised

<p class="lead">com-LiveJournal: 4M vertices, 35M edges. Compute time, shorter is better. Each engine at its best thread count.</p>

<!-- bench-chart -->

<p class="more" markdown>Each panel has its own scale. i7-14700; cuGraph on an RTX 4060. [All graphs, ties and limits](benchmarks.md)</p>

## Everything a network analysis needs

<p class="lead">One tool from raw edge list to finished figure.</p>

<div class="grid cards" markdown>

-   :material-database-import:{ .lg .middle } **Ingest & store**

    ---

    Stream CSV edge lists (~1 MiB buffer); read GraphML,
    Pajek, DOT, node-link JSON; export them all back, verified lossless.

-   :material-chart-line:{ .lg .middle } **Analyze**

    ---

    80+ commands: centralities, structure, communities, distances, flows,
    robustness, triad census, power-law fits. Core algorithms are
    cross-checked against NetworkX.

-   :material-shape-plus:{ .lg .middle } **Generate**

    ---

    Barabási–Albert, Erdős–Rényi, Watts–Strogatz, SBM, configuration model
    and more. The same `--seed` gives the same graph, bit for bit.

-   :material-vector-circle:{ .lg .middle } **Visualize**

    ---

    Interactive HTML viewer or publication-ready SVG, community-colored with
    an Okabe–Ito palette, plus the P(k) / log-log CCDF figure.

-   :material-speedometer:{ .lg .middle } **Scale**

    ---

    1M vertices / 10M arcs in ~100 MiB; PageRank in
    0.03 s on 28 threads, 0.22 s on one. Declarative
    `run` pipelines load the graph once.

-   :material-check-decagram:{ .lg .middle } **Correctness**

    ---

    100 unit tests plus a NetworkX
    crosscheck on every push. Karate modularity matches NetworkX exactly.

</div>

## Built for the command line

<div class="trio" markdown>
<div markdown>
### Composable
Every command writes `table`, `csv`, `tsv`, `json` or `jsonl` to stdout, ready for `jq`, `awk`, `gnuplot` and cron.
</div>
<div markdown>
### Reproducible
Generators are seeded, and every cross-check against NetworkX pins its tolerance.
</div>
<div markdown>
### Interactive speed
PageRank, components, k-core and triangles each take under 0.1 s on a graph with a million vertices, on 28 threads.
</div>
</div>

## Start here

<div class="paths" markdown>
[**Getting started** Install it and analyze a first graph in 60 seconds.](getting-started.md)
[**Quickstart tour** A guided walk through a 100k-node scale-free network.](tutorials/quickstart.md)
[**User guide** Task by task, from ingest to visualization.](userguide/ingest.md)
[**Gallery** Figures, and the commands that made them.](gallery.md)
</div>
