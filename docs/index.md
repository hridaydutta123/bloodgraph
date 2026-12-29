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
  <pre><span class="cmd">$</span> <span class="cmd">bloodgraph generate</span> --model barabasi-albert --nodes <span class="num">100000</span> --m <span class="num">5</span> --seed <span class="num">42</span> -o net.bgraph
<span class="out">generated: n=100000 m=499990 in 60 ms</span>
<span class="cmd">$</span> <span class="cmd">bloodgraph pagerank</span> net.bgraph --top 5
<span class="out">33  0.1009...   0  0.0969...   32  0.0716...</span>
<span class="cmd">$</span> <span class="cmd">bloodgraph communities</span> net.bgraph --algorithm louvain
<span class="out">✔ 6 communities · Q = 0.361 · 61 ms</span></pre>
</div>

</div>

<div class="stats" markdown>

<div class="stat"><span class="n">82</span><span class="l">commands</span></div>
<div class="stat"><span class="n">1M</span><span class="l">vertices / 100 MiB</span></div>
<div class="stat"><span class="n">0.73 s</span><span class="l">pagerank @ 1M</span></div>
<div class="stat"><span class="n">87</span><span class="l">unit tests</span></div>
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

    1M vertices / 10M arcs in ~100 MiB; PageRank in 0.73 s. Declarative
    `run` pipelines load the graph once.

-   :material-check-decagram:{ .lg .middle } **Correctness**

    ---

    A release gate, not a hope: 87 hand-verified unit tests plus a NetworkX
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
