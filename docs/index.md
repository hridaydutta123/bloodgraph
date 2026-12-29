---
hide:
  - navigation
  - toc
---

# BloodGraph

**Network science from the terminal.** One self-contained binary, zero dependencies —
ingest, analyze, visualize and export graphs of up to millions of vertices,
entirely from the command line.

[Get started](getting-started.md){ .md-button .md-button--primary }
[Command reference](reference/index.md){ .md-button }

```console
$ curl -fsSLO https://github.com/hridaydutta123/bloodgraph/releases/latest/download/bloodgraph
$ chmod +x bloodgraph
$ bloodgraph generate --model barabasi-albert --nodes 100000 --m 5 --seed 42 -o net.bgraph
$ bloodgraph pagerank net.bgraph --top 5
```

## What it does

| | |
|---|---|
| **Ingest & store** | Stream CSV edge lists (~1 MiB buffer, never fully resident); read GraphML, Pajek, DOT, node-link JSON; export them all back losslessly. |
| **Analyze** | 80+ commands: centralities, structure, communities, distances, flows, robustness, triad census, power-law fits — every one cross-checked against NetworkX. |
| **Generate** | Barabási–Albert, Erdős–Rényi, Watts–Strogatz, SBM, configuration model, and more — deterministic under `--seed`. |
| **Visualize** | Interactive HTML viewer or publication-ready SVG, plus a degree-distribution figure with log-log CCDF. |
| **Scale** | 1M vertices / 10M arcs in ~100 MiB; PageRank in 0.73 s. Declarative `run` pipelines load the graph once. |

## Why a CLI?

- **Composable** — every command reads a graph and writes to stdout with
  `--format table|csv|tsv|json|jsonl`, so `jq`, `gnuplot`, `awk` and cron
  jobs are first-class citizens.
- **Reproducible** — seeded generators, deterministic algorithms, pinned
  tolerance in every crosscheck.
- **Fast enough to be interactive** — see the [benchmarks](benchmarks.md).

## Correctness as a release gate

Every algorithm ships with permanent acceptance coverage: 86 unit tests with
hand-verified answers, plus a NetworkX crosscheck across 9 algorithm
families. Karate Club modularity matches NetworkX exactly; weighted
betweenness agrees to 2.8e-14. Read how in [Correctness](correctness.md).

## Where to go next

- [Getting started](getting-started.md) — install, first graph in 60 seconds.
- [Quickstart tour](tutorials/quickstart.md) — a guided walk through a
  100k-node scale-free network.
- [User guide](userguide/ingest.md) — task-oriented chapters.
- [Command reference](reference/index.md) — every command, every flag,
  NetworkX equivalent included.
- [Examples gallery](gallery.md) — pictures first.
