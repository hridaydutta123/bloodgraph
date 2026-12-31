---
description: "Split a network into groups and measure how good the split is."
---

# Communities

*How does this network split into groups?* Three detectors, one quality
score. With several threads, `louvain` and `label-prop` vary slightly between runs;
[`--deterministic`](scale.md#the-same-answer-every-time) prevents that.

!!! warning "Weights are ignored"

    All three detectors use the links only, not their weights. If the weights carry the meaning
    — how often two products were bought together, how strong a tie is — a weighted detector
    elsewhere may find a better split. We measured that on a shop's orders in the
    [retail use case](../usecases/shop.md#where-igraph-does-it-better).

## The three algorithms

```console
$ bloodgraph communities net.bgraph --algorithm louvain
```

| Algorithm | How it works | When to use |
|---|---|---|
| `louvain` (default) | greedy modularity optimization over communities | the default for anything medium-to-large; O(m log n)-ish |
| `greedy` | Clauset–Newman–Moore; agglomerates the pair with the best modularity gain | small graphs where you want the classic hierarchical merge |
| `label-prop` | labels spread along edges until consensus | fastest; noisy on heterogeneous density, good for a first look |

## The Karate example

Louvain on the Karate Club graph finds the textbook split:

```console
$ bloodgraph communities karate.bgraph --algorithm louvain
```

```
community  size
---------  ----
0          6
1          6
2          2
3          3
4          11
5          6
```

The greedy (CNM) result on Karate matches NetworkX exactly, giving identical
community sets, identical modularity Q = 0.380670611 (see
[Correctness](../correctness.md)).

## Exporting membership

`--membership` emits the vertex→community mapping (plus a color label for
visualization):

```console
$ bloodgraph communities net.bgraph --algorithm louvain --membership --format json
```

Feed the same partition straight into
[`visualize`](visualize.md), which colors communities with an
Okabe–Ito colorblind-safe palette.

## Judging a partition

| Command | Metric |
|---|---|
| `modularity-score` | Louvain modularity Q (global; `--per-community` for the breakdown) |
| `conductance` | per-community conductance: how sealed-off each group is |
| `coverage` | fraction of arcs that stay inside communities |

```console
$ bloodgraph modularity-score karate.bgraph
```

```
metric           value
---------------  ------------------
modularity_q     0.41978961209730437
num_communities  4
```

## Tips

- **Compare algorithms.** Louvain and CNM can differ
  on noisy graphs; a large Q gap is a signal your data has weak structure.
- **Deterministic**: no random restarts, so reruns are identical, safe to
  diff in CI.
- **Ground truth?** Generate an SBM graph with `--blocks`, run detection,
  and measure recovery against the known partition (the crosscheck does
  exactly this).
