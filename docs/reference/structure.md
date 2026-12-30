---
description: "Cohesion, substructure, distances and distributions."
---

# Structure

Cohesion, substructure, distances, distributions. Single-value commands
emit a `metric`/`value` table (JSON: `{"metric": ..., "value": ...}`).

## Connectivity

| Command | Signature | Algorithm | nx |
|---|---|---|---|
| `components` | `components <g> [--membership]` | union-find; `--membership` lists each vertex | `nx.connected_components` |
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
| `clustering` | global; `--local` per-vertex; `--average` their mean; `--weighted-clustering` | `nx.transitivity` / `nx.clustering` (weighted: Onnela, `weight=`) |
| `transitivity` | alias of global clustering | `nx.transitivity` |
| `kcore` | per-vertex core numbers; directed graphs use in + out degree | `nx.core_number` |
| `ktruss` | truss number of every edge; `--k K -o out.bgraph` saves the K-truss | `nx.k_truss` |
| `density` | edges / possible edges | `nx.density` |
| `average-neighbor-degree` | knn(v) | `nx.average_neighbor_degree` |

```console
$ bloodgraph triangles k.bgraph
metric     value
---------  -----
triangles  45
```

A **k-truss** is the largest part of a network where every edge belongs to at least k − 2 triangles.
It finds tighter groups than a k-core. The truss number of an edge is the largest such k. In Python:
`g.truss_numbers()` and `g.k_truss(4)`.

```console
$ bloodgraph ktruss k.bgraph --top 3
source  target  truss
------  ------  -----
0       1       5
0       2       5
0       3       5
```

## Directed structure

| Command | Notes | nx |
|---|---|---|
| `reciprocity` | fraction of arcs with a reverse arc | `nx.reciprocity` |
| `dyad-census` | mutual / asymmetric / null | `nx.reciprocity_graph` dyad counts |
| `triad-census` | all 16 Davis–Leinhardt types, exact | `nx.triadic_census` |
| `has-cycle` | Kahn's algorithm; undirected graphs too | `nx.find_cycle` existence |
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
| `small-world` | σ vs a random graph with the same mean degree: C = k/(n−1), L = ln n / ln k | — (Humphries–Gurney) |
| `spectral-radius` | power iteration, also on bipartite and directed graphs | `nx.adjacency_spectrum` max |
| `assortativity` | degree Pearson r; directed graphs: out-degree of the source vs in-degree of the target | `nx.degree_assortativity_coefficient` |

```console
$ bloodgraph small-world k.bgraph
metric         value
-------------  -------------------
sigma          1.767507059856851
...
```

## Distributions

| Command | Output |
|---|---|
| `degree-distribution` | degree histogram (`degree`, `count`); `--svg -o f.svg` renders the P(k) + log-log CCDF figure |
| `powerlaw-fit` | fitted `gamma`, `d_min`, `n_tail`, KS statistic. Discrete maximum likelihood; the tail starts where the KS distance is smallest (Clauset–Shalizi–Newman), or at `--min-degree K` |
| `rich-club` | coefficient φ(k) per degree level |

**nx** for fits: `igraph.power_law_fit` or the `powerlaw` package, not core NetworkX. igraph
shrinks the exponent for tails under 50 vertices; BloodGraph reports the plain estimate.
