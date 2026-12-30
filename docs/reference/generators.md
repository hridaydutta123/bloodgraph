---
description: "Every random graph model and its parameters."
---

# Generators

## `generate`

```
generate --model M --nodes N -o <out.bgraph> [--m K] [--prob P]
         [--blocks K] [--probability-in P] [--probability-out P] [--seed N]
```

| Model | Required flags | Output | Complexity |
|---|---|---|---|
| `barabasi-albert` | `--nodes --m` | n, m = n·k approx | O(n·m), half-edge buffer |
| `erdos-renyi` | `--nodes --prob` | G(n, p) | O(n²) |
| `watts-strogatz` | `--nodes --m --prob` | ring lattice, `--prob` rewired | O(n·m) |
| `sbm` | `--nodes --blocks --probability-in --probability-out` | planted partition | O(n²/b + …) |
| `configuration` | `--nodes --m` | degree-sequence random graph | O(m) expected |
| `complete` | `--nodes` | K_n | O(n²) |
| `star` | `--nodes` | hub + leaves | O(n) |
| `grid` | `--nodes` (a square number), or `--nodes ROWS --m COLUMNS` | lattice | O(n) |
| `random-regular` | `--nodes --m` (n·d even, d < n) | every vertex has degree d; no loops or repeats | O(m) expected |

All models accept `--seed` and are **bit-deterministic** for a given seed
(unit-tested across releases).

**NetworkX equivalents**: `barabasi_albert_graph`, `erdos_renyi_graph`,
`watts_strogatz_graph`, `random_partition_graph`, `configuration_model`,
`complete_graph`, `star_graph`, `grid_graph`, `random_regular_graph`,
the same generators persisted to `.bgraph`.

```console
$ bloodgraph generate --model barabasi-albert --nodes 200 --m 2 --seed 7 -o ba.bgraph
generated: n=200 m=794 in 0 ms -> ba.bgraph
```

!!! warning "erdos-renyi is O(n²)"
    G(n, p) materializes the full adjacency; fine to n≈100k, beyond that
    prefer `barabasi-albert` or `configuration` (sparse construction).
