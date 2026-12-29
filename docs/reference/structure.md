---
description: "Cohesion, substructure, distances and distributions."
---

# Structure

Cohesion, substructure, distances, distributions. Single-value commands
emit a `metric`/`value` table (JSON: `{"metric": ..., "value": ...}`).

## Connectivity

| Command | Signature | Algorithm | nx |
|---|---|---|---|
| `components` | `components <g>` | union-find | `nx.connected_components` |
| `strongly-connected` | `strongly-connected <g>` | iterative Tarjan | `nx.strongly_connected_components` |
| `bipartite` | `bipartite <g> [--membership]` | BFS 2-coloring; reports odd-cycle conflict | `nx.is_bipartite` |
| `bipartite-projection` | `bipartite-projection <g> [--side 0] -o out.bgraph` | weighted one-mode projection | `nx.weighted_projected_graph` |
| `articulation` | `articulation <g>` | DFS cut vertices | `nx.articulation_points` |
| `bridges` | `bridges <g>` | bridge edges | `nx.bridges` |

```console
$ bloodgraph components k.bgraph
metric      value
----------  -----
components  1
largest     34
```

## Subgraph counts

| Command | Notes | nx |
|---|---|---|
| `triangles` | total; `--per-vertex` for counts per vertex | `nx.triangles` |
| `clustering` | global; `--local` per-vertex; `--weighted-clustering` | `nx.transitivity` / `nx.clustering` |
| `transitivity` | alias of global clustering | `nx.transitivity` |
| `kcore` | per-vertex core numbers | `nx.core_number` |
| `density` | m / C(n,2) | `nx.density` |
| `average-neighbor-degree` | knn(v) | `nx.average_neighbor_degree` |

```console
$ bloodgraph triangles k.bgraph
metric     value
---------  -----
triangles  45
```

## Directed structure

| Command | Notes | nx |
|---|---|---|
| `reciprocity` | fraction of arcs with a reverse arc | `nx.reciprocity` |
| `dyad-census` | mutual / asymmetric / null | `nx.reciprocity_graph` dyad counts |
| `triad-census` | all 16 Davis–Leinhardt types, exact | `nx.triadic_census` |
| `has-cycle` | Kahn's algorithm | `nx.find_cycle` existence |
| `reachability` | per-vertex reachable count | — (BFS per vertex) |

```console
$ bloodgraph dyad-census deps.bgraph
metric      value
----------  -----
mutual      2
asymmetric  2
null        2
```

## Distances (undirected)

| Command | Notes | Complexity |
|---|---|---|
| `diameter --exact` | all-pairs BFS | O(n·m) |
| `diameter --approximate` | double-sweep lower bound | O(m) |
| `radius` / `center` / `periphery` | eccentricity extrema; center/periphery sets match nx exactly | O(n·m) |
| `eccentricity` | per-vertex | O(n·m) |
| `average-path-length` | exact mean distance | O(n·m) |
| `wiener-index` | Σ distances, unordered pairs | O(n·m) |

```console
$ bloodgraph diameter k.bgraph --exact
metric    value
--------  -----
diameter  5
$ bloodgraph wiener-index k.bgraph
metric        value
------------  ------
wiener_index  1351.0
```

## Global scores

| Command | Notes | nx |
|---|---|---|
| `efficiency` | global + mean local | `nx.global_efficiency`, `nx.local_efficiency` |
| `efficiency-per-vertex` | local per vertex | `nx.local_efficiency` (per node) |
| `small-world` | σ vs degree-lattice baseline | — (Humphries–Gurney) |
| `spectral-radius` | power iteration | `nx.adjacency_spectrum` max |
| `assortativity` | degree Pearson r | `nx.degree_assortativity_coefficient` |

```console
$ bloodgraph small-world k.bgraph
metric         value
-------------  -------------------
sigma          1.733538298200088
...
```

## Distributions

| Command | Output |
|---|---|
| `degree-distribution` | degree histogram (`degree`, `count`); `--svg -o f.svg` renders the P(k) + log-log CCDF figure |
| `powerlaw-fit` | fitted `gamma`, `d_min`, `n_tail`, KS statistic (Clauset–Shalizi–Newman style) |
| `rich-club` | coefficient φ(k) per degree level |

**nx** for fits: `powerlaw` package (`Fit`), not core NetworkX.
