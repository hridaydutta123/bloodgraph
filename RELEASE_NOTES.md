# BloodGraph 0.1.0 → see CHANGELOG; current release 0.2.0

A lightweight, standalone CLI network-science engine written in Blood
(memory-safe, no GC, native executables). CLI-only by design.

## Highlights

- **Fast**: at 20k nodes / 400k arcs, PageRank < 5 ms and import 40 ms —
  6–50× faster than NetworkX 3.7 and ahead of python-igraph 1.0.0 on every
  measured workload (bench/RESULTS.md).
- **Lean**: 404 KB stripped binary, zero-overhead `.bgraph` storage
  (1M nodes / 10M arcs = 48 MB), ~95 MiB RAM at 1M scale.
- **Validated**: 28 unit tests + 9 algorithm families cross-checked against
  NetworkX to tight tolerances on every commit (CI).
- **Complete CLI**: import/convert (CSV, GraphML), 17 analysis commands,
  generators, filters, sampling, batch `analyze` and declarative `run`
  experiment.toml pipelines, 5 output formats.

## Honest limitations

- Pinned Blood 0.0.23 (pre-alpha) has a flaky compiler-query bug; CI and
  scripts/bt.sh retry around it.
- Parallel paths (`--threads`) are correctness-validated but not yet faster
  than sequential at 1M scale.
- Out-of-core (external-memory) execution is planned.

## Install

Requires the [Blood toolchain](https://blood-lang.org) and Clang 16+.

```sh
git clone https://github.com/<owner>/bloodgraph && cd bloodgraph
./scripts/install.sh
bloodgraph doctor
```
