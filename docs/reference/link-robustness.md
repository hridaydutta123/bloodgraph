---
description: "Link prediction, attack tolerance, bridges and articulation points."
---

# Link prediction & robustness

## `link-score`

```
link-score <g.bgraph> --from V --to W
```

Scores **one vertex pair** with all four standard predictors at once:

| Field | Definition |
|---|---|
| `common_neighbors` | \|Γ(u) ∩ Γ(v)\| |
| `jaccard` | common / \|Γ(u) ∪ Γ(v)\| |
| `adamic_adar` | Σ 1 / ln(deg(w)) over shared neighbors |
| `resource_allocation` | Σ 1 / deg(w) over shared neighbors |
| `preferential_attachment` | deg(u)·deg(v) |

**nx**: `nx.jaccard_coefficient`, `nx.adamic_adar_index`,
`nx.resource_allocation_index`, `nx.preferential_attachment`; BloodGraph
computes all four in one call.

```console
$ bloodgraph link-score k.bgraph --from 0 --to 12
metric                   value
-----------------------  --------------------
common_neighbors         1
jaccard                  0.058823529411764705
adamic_adar              0.5581106265512472
resource_allocation      0.16666666666666666
preferential_attachment  32.0
```

## `link-prediction`

```
link-prediction <g.bgraph> --from V --to W
```

Same computation and output as `link-score` under the link-prediction
name, kept for script compatibility.

## `robustness`

```
robustness <g.bgraph> [--strategy degree|betweenness|random]
```

Targeted-attack simulation: rank vertices by degree once, remove them from the
top, and report the largest component's fraction
at each removal percentage (`removed_pct`, `lcc_fraction`). **nx**:
no single call; this is the classic targeted-attack experiment.

```console
$ bloodgraph robustness k.bgraph
removed_pct  lcc_fraction
-----------  --------------------
10           0.5882352941176471
20           0.23529411764705882
30           0.14705882352941177
...
```

## `articulation`

Cut vertices: removing one disconnects the graph. DFS-based,
O(n+m). **nx**: `nx.articulation_points`.

```console
$ bloodgraph articulation k.bgraph
vertex  articulation
------  ------------
0       yes
```

## `bridges`

Cut edges: removing one disconnects the graph. **nx**: `nx.bridges`.

```console
$ bloodgraph bridges k.bgraph
source  target
------  ------
0     11
```
