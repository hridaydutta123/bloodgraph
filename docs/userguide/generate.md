---
description: "Synthetic networks from every classic model, reproducible from a seed."
---

# Generating networks

`generate` builds synthetic graphs for benchmarks, for testing analysis
code, for teaching. All models are **deterministic** under `--seed`.

```console
$ bloodgraph generate --model barabasi-albert --nodes 100000 --m 5 --seed 42 -o net.bgraph
```

## The models

| Model | Flags | What it mimics |
|---|---|---|
| `barabasi-albert` | `--nodes --m` | scale-free networks (preferential attachment) |
| `erdos-renyi` | `--nodes --prob` | classical random graphs G(n, p) |
| `watts-strogatz` | `--nodes --m --prob` | small-world (ring lattice + rewiring) |
| `sbm` | `--nodes --blocks --probability-in --probability-out` | planted communities |
| `configuration` | `--nodes --m` | degree-heterogeneous random graphs |
| `complete`, `star`, `grid` | `--nodes` | teaching fixtures / worst cases |
| `random-regular` | `--nodes --m` | degree-uniform baselines |

Example: a planted-partition graph for testing community detection:

```console
$ bloodgraph generate --model sbm --nodes 600 --blocks 3 \
    --probability-in 0.3 --probability-out 0.02 --seed 1 -o sbm.bgraph
$ bloodgraph communities sbm.bgraph --algorithm louvain
```

## Picking a model

- **Testing a pipeline end to end** → `barabasi-albert` with realistic
  n/m (it has hubs, small diameter, heavy-tailed degrees, the properties
  that break naive implementations).
- **Testing community detection** → `sbm`; you know the ground truth
  blocks, so you can measure recovery. The crosscheck harness does this.
- **Testing shortest paths / flows** → `erdos-renyi` above the
  connectivity threshold, or `grid` for predictable topology.
- **Stress-testing memory** → `configuration` at fixed degree sequence.

## Determinism

Same `--seed`, same graph, bit for bit, across platforms and releases
(generators are covered by the unit tests). Without `--seed` you get a
fresh random draw each run.

## Measuring them

```console
$ bloodgraph generate --model barabasi-albert --nodes 200 --m 2 --seed 7 -o ba.bgraph
$ bloodgraph powerlaw-fit ba.bgraph
$ bloodgraph degree-distribution ba.bgraph --svg -o dist.svg
```

!!! note "Scale check before you commit"
    `plan` estimates runtime and memory for a given algorithm on your
    graph *before* you run it; see [Working at scale](scale.md).
