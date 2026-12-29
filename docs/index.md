---
hide:
  - navigation
  - toc
---

# BloodGraph

Network science from the terminal. One self-contained binary that ingests,
analyzes, visualizes and exports graphs of up to millions of vertices,
entirely from the command line.

<div class="hero-buttons" markdown>
[Documentation](getting-started.md){ .md-button .md-button--primary }
[Command reference](reference/index.md){ .md-button }
[Gallery](gallery.md){ .md-button }
[Benchmarks](benchmarks.md){ .md-button }
[GitHub :material-github:](https://github.com/hridaydutta123/bloodgraph){ .md-button }
</div>

```console
$ bloodgraph import karate.csv -o k.bgraph
imported: n=34 m=156 in 0 ms -> k.bgraph
$ bloodgraph pagerank k.bgraph --top 3
vertex  pagerank
------  -------------------
33      0.1009191800291753
0       0.0969972878635877
32      0.07169322420013981
$ bloodgraph communities k.bgraph --algorithm louvain
community  size
---------  ----
0          6
1          6
2          2
3          3
4          11
5          6
$ bloodgraph visualize k.bgraph --svg -o karate.svg
wrote SVG (FR layout, 34 vertices) -> karate.svg
```

## What it does

<div class="grid cards" markdown>

-   **Ingest and store**

    ---

    Stream CSV edge lists with a ~1 MiB buffer, so the file is never fully
    resident. Read GraphML, Pajek, DOT and node-link JSON, and export them
    all back. Round-trips are verified lossless.

-   **Analyze**

    ---

    80+ commands for centralities, structure, communities, distances, flows,
    robustness, triad census and power-law fits, each cross-checked against
    NetworkX.

-   **Generate**

    ---

    Barabási–Albert, Erdős–Rényi, Watts–Strogatz, SBM, configuration model
    and more. Seeded runs are deterministic bit for bit.

-   **Visualize**

    ---

    An interactive HTML viewer or a publication-ready SVG, colored by
    community, plus the P(k) and log-log CCDF figure.

-   **Scale**

    ---

    1M vertices and 10M arcs in about 100 MiB, PageRank in 0.73 s.
    Declarative pipelines load the graph once.

-   **Correctness**

    ---

    87 hand-verified unit tests and a NetworkX crosscheck run on every push.
    Karate Club modularity matches NetworkX exactly.

</div>

## Why a CLI?

- Every command writes `--format table|csv|tsv|json|jsonl` to stdout, so
  `jq`, `gnuplot`, `awk` and cron jobs plug in directly.
- Seeded generators, deterministic algorithms and pinned tolerances in every
  crosscheck make runs reproducible.
- Fast enough to be interactive. The [benchmarks](benchmarks.md) page
  documents the machine and flags behind every number.

## Where to go next

- [Getting started](getting-started.md)
- [Quickstart tour](tutorials/quickstart.md)
- [User guide](userguide/ingest.md)
- [Command reference](reference/index.md)
- [Examples gallery](gallery.md)
