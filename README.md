# BloodGraph

A lightweight, standalone CLI network-science engine written in
[Blood](https://blood-lang.org). Goals: minimum peak RAM, maximum graph
capacity, minimum algorithm time, fastest ingestion, smallest footprint —
on ordinary commodity hardware.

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

## Correctness & benchmarks

- `scripts/bt.sh blood test` — 28 hand-verified unit tests.
  (`bt.sh` retries around a known flaky Blood 0.0.23 compiler query bug.)
- `python3 bench/crosscheck.py` — NetworkX cross-validation of 9 algorithm
  families (needs `networkx`, `scipy`).
- `bench/RESULTS.md` — recorded head-to-head results vs NetworkX and
  python-igraph; `bench/BASELINE.md` — performance history and hotspots.
  No performance claim is made without a recorded run.

At BA 20k nodes / 400k arcs (best of 3, cold start): import 0.040 s,
PageRank <5 ms, triangles 20 ms, k-core <5 ms — against NetworkX 3.7
(0.22–0.28 s per workload) and python-igraph 1.0.0 (competitive; see
RESULTS.md for the full table).

## Status

P0–P10 implemented (toolchain, storage, CLI, algorithms, optimization,
parallel paths, batch pipelines). Known limitations in `CHANGELOG.md`:
the pinned Blood 0.0.23 compiler has a flaky query bug (retried in CI),
`--threads` is validated but not yet faster at 1M scale, and out-of-core
execution is planned for the next release.
