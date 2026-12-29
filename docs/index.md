---
hide:
  - navigation
  - toc
---

<div class="hero" markdown>

# BloodGraph

<p class="hero-sub">
<strong>Network science from the terminal.</strong> One self-contained binary, zero
dependencies — ingest, analyze, visualize and export graphs of up to
millions of vertices, entirely from the command line.
</p>

<div class="hero-buttons" markdown>
[Documentation](getting-started.md){ .md-button .md-button--primary }
[Command reference](reference/index.md){ .md-button }
[Gallery](gallery.md){ .md-button }
[Benchmarks](benchmarks.md){ .md-button }
[GitHub :material-github:](https://github.com/hridaydutta123/bloodgraph){ .md-button }
</div>

<div class="hero-term">
  <div class="bar"><span></span><span></span><span></span></div>
  <pre><span class="cmd">$</span> <span class="cmd">bloodgraph import</span> karate.csv -o k.bgraph
<span class="out">imported: n=34 m=156 in 0 ms -> k.bgraph</span>
<span class="cmd">$</span> <span class="cmd">bloodgraph pagerank</span> k.bgraph --top 3
<span class="out">33  0.1009...   0  0.0969...   32  0.0716...</span>
<span class="cmd">$</span> <span class="cmd">bloodgraph communities</span> k.bgraph --algorithm louvain
<span class="out">✔ 4 communities · Q = 0.420 ·</span> <span class="num">78 edges</span></pre>
</div>

</div>

<div class="stats" markdown>

<div class="stat"><span class="n">82</span><span class="l">commands</span></div>
<div class="stat"><span class="n">1M</span><span class="l">vertices / 100 MiB</span></div>
<div class="stat"><span class="n">30/30</span><span class="l">fastest CPU engine</span></div>
<div class="stat"><span class="n">100</span><span class="l">unit tests</span></div>
<div class="stat"><span class="n">9</span><span class="l">families vs NetworkX</span></div>

</div>

## What it does

<div class="grid cards" markdown>

-   :material-database-import:{ .lg .middle } **Ingest & store**

    ---

    Stream CSV edge lists (~1 MiB buffer, never fully resident); read GraphML,
    Pajek, DOT, node-link JSON; export them all back — verified lossless.

-   :material-chart-line:{ .lg .middle } **Analyze**

    ---

    80+ commands: centralities, structure, communities, distances, flows,
    robustness, triad census, power-law fits — every one cross-checked
    against NetworkX.

-   :material-shape-plus:{ .lg .middle } **Generate**

    ---

    Barabási–Albert, Erdős–Rényi, Watts–Strogatz, SBM, configuration model
    and more — deterministic under `--seed`, bit for bit.

-   :material-vector-circle:{ .lg .middle } **Visualize**

    ---

    Interactive HTML viewer or publication-ready SVG, community-colored with
    an Okabe–Ito palette, plus the P(k) / log-log CCDF figure.

-   :material-speedometer:{ .lg .middle } **Scale**

    ---

    1M vertices / 10M arcs in ~100 MiB; PageRank in 0.05 s on 28 threads, 0.42 s on one. Declarative
    `run` pipelines load the graph once.

-   :material-check-decagram:{ .lg .middle } **Correctness**

    ---

    A release gate, not a hope: 100 unit tests plus a NetworkX
    crosscheck on every push. Karate modularity matches NetworkX exactly.

</div>

## Why a CLI?

- **Composable** — every command reads a graph and writes to stdout with
  `--format table|csv|tsv|json|jsonl`, so `jq`, `gnuplot`, `awk` and cron
  jobs are first-class citizens.
- **Reproducible** — seeded generators, deterministic algorithms, pinned
  tolerance in every crosscheck.
- **Fast enough to be interactive** — see the [benchmarks](benchmarks.md).

## Where to go next

- [Getting started](getting-started.md) — install, first graph in 60 seconds.
- [Quickstart tour](tutorials/quickstart.md) — a guided walk through a
  100k-node scale-free network.
- [User guide](userguide/ingest.md) — task-oriented chapters.
- [Command reference](reference/index.md) — every command, every flag,
  NetworkX equivalent included.
- [Examples gallery](gallery.md) — pictures first.
