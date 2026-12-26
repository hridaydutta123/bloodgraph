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

## Commands

`doctor` · `import` · `info` · `stats` · `degree` · `pagerank` ·
`betweenness` · `closeness` · `eigenvector` · `communities` · `components` ·
`triangles` · `clustering` · `kcore` · `shortest-path` · `diameter` ·
`assortativity` · `filter` · `sample` · `generate` · `analyze` ·
`benchmark` · `plan` · `convert`/`run` (planned)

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

- `blood test` — 15 hand-verified unit tests.
- `python3 bench/crosscheck.py` — NetworkX cross-validation (needs
  `networkx`, `scipy`).
- `bench/BASELINE.md` — recorded performance history and hotspots.
  No performance claim is made without a recorded run.

## Status

P0–P5 complete (toolchain, storage, CLI, algorithms, first optimization).
Next: import streaming, oriented-subrange triangles, parallel algorithms (P8),
out-of-core execution (P6), GraphML conversion and `experiment.toml` (P10).
