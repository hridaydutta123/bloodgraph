---
description: "Community detection and partition quality."
---

# Communities

## `communities`

```
communities <g.bgraph> [--algorithm louvain|label-prop|greedy] [--membership]
```

| Algorithm | Method | Deterministic |
|---|---|---|
| `louvain` (default) | multi-level modularity optimization with refinement | with 1 thread or `--deterministic` |
| `greedy` | Clauset–Newman–Moore agglomeration; ties break to the smallest community-pair key | yes |
| `label-prop` | asynchronous label propagation | with 1 thread or `--deterministic` |

All three use the graph's structure only: edge weights are ignored, and
directed graphs are refused.

Default output: per-community `size` table. `--membership`: per-vertex
`vertex` / `label` / `community` rows (works with every format).

```console
$ bloodgraph communities k.bgraph --algorithm louvain
community  size
---------  ----
0          11
1          5
2          12
3          6
```

**nx**: `greedy_modularity_communities` for `greedy` (identical sets and
Q on Karate; only listing order may differ through tie-breaking),
`louvain_communities` for `louvain` (a heuristic: compare modularity, not
labels; 0.4198 on Karate).

Complexity: Louvain ~O(m) per level; CNM O(merges × P) where P is the
current inter-community pair count; fine up to a few thousand edges, use
`louvain` beyond.

## `modularity-score`

```
modularity-score <g.bgraph> [--per-community]
```

Louvain modularity Q of the detected partition + community count.
**nx**: `nx.community.modularity(G, louvain_partition, weight=None)`.

```console
$ bloodgraph modularity-score k.bgraph
metric           value
---------------  ------------------
modularity_q     0.41978961209730437
num_communities  4
```

## `conductance`

```
conductance <g.bgraph>
```

Per-community conductance on the Louvain partition: crossing arcs over
the degree sum of the smaller side. **nx**: `nx.algorithms.community.conductance`.

## `coverage`

```
coverage <g.bgraph>
```

Fraction of arcs whose endpoints share a community. **nx**:
`nx.community.partition_quality` (coverage).
