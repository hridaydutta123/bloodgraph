# Communities

## `communities`

```
communities <g.bgraph> [--algorithm label-prop|louvain|greedy] [--membership]
```

| Algorithm | Method | Deterministic |
|---|---|---|
| `louvain` (default) | greedy modularity optimization | yes |
| `greedy` | Clauset–Newman–Moore agglomeration; ties break to the smallest community-pair key | yes |
| `label-prop` | label propagation | yes |

Default output: per-community `size` table. `--membership`: per-vertex
`vertex` / `label` / `community` rows (works with every format).

```console
$ bloodgraph communities k.bgraph --algorithm louvain
community  size
---------  ----
0          6
1          6
2          2
3          3
4          11
5          6
```

**nx**: `greedy_modularity_communities` for `greedy` (identical sets and
Q on Karate; only listing order may differ through tie-breaking),
`community.louvain` for `louvain` (identical partition on the acceptance
fixture).

Complexity: Louvain ~O(m) per level; CNM O(merges × P) where P is the
current inter-community pair count; fine up to a few thousand edges, use
`louvain` beyond.

## `modularity-score`

```
modularity-score <g.bgraph> [--per-community]
```

Louvain modularity Q of the detected partition + community count.
**nx**: `nx.community.modularity(G, louvain_partition)`.

```console
$ bloodgraph modularity-score k.bgraph
metric           value
---------------  ------------------
modularity_q     0.3613576594345825
num_communities  6
```

## `conductance`

```
conductance <g.bgraph>
```

Per-community conductance on the Louvain partition: crossing arcs over
total incident arcs. **nx**: `nx.algorithms.community.conductance`.

## `coverage`

```
coverage <g.bgraph>
```

Fraction of arcs whose endpoints share a community. **nx**:
`nx.community.partition_quality` (coverage).
