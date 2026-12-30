---
description: "Cohesion, distances and distributions: the shape of a network."
---

# Structure & distances

*What shape is this network?* Cohesion, substructure, and the distance
statistics that characterize it.

## Cohesion and substructure

| Command | What it reports |
|---|---|
| `components` | connected components (union-find) |
| `strongly-connected` | SCCs of a digraph (iterative Tarjan) |
| `triangles` | triangle counts, total or `--per-vertex` |
| `clustering` | global transitivity; `--local` for per-vertex, `--average` for their mean |
| `transitivity` | the NetworkX name for global clustering |
| `kcore` | k-core decomposition (per-vertex core numbers) |
| `ktruss` | k-truss decomposition: how deep each edge sits in triangles; `--k K -o` saves the K-truss |
| `assortativity` | degree assortativity: do hubs attach to hubs? |
| `reciprocity`, `dyad-census` | directed mutual/asymmetric/null fractions |
| `triad-census` | all 16 Davis–Leinhardt triad types |
| `density` | edges over possible edges |
| `bipartite` | 2-colorability check (reports odd-cycle conflict) |
| `bipartite-projection` | weighted one-mode projection of a bipartite graph |
| `average-neighbor-degree` | knn(v) |
| `articulation`, `bridges` | cut vertices and cut edges |

## Distance statistics

| Command | What it reports |
|---|---|
| `diameter --exact` | all-pairs BFS; `--approximate` for a double-sweep lower bound |
| `radius`, `center`, `periphery` | eccentricity extrema |
| `eccentricity` | per-vertex eccentricity |
| `average-path-length` | exact mean shortest path |
| `wiener-index` | sum of distances over all unordered pairs |
| `efficiency` | global (and `efficiency-per-vertex` local) efficiency |
| `small-world` | σ vs a random graph with the same mean degree |
| `spectral-radius` | largest adjacency eigenvalue (power iteration) |

```console
$ bloodgraph diameter karate.bgraph --exact
$ bloodgraph center karate.bgraph
$ bloodgraph small-world karate.bgraph
```

```
metric         value
-------------  -------------------
sigma          1.767507059856851
clustering     0.2556818181818182
clustering_ER  0.13903743315508021
path_length    2.408199643493761
path_ER        2.3146511196218422
```

σ ≈ 1.8: Karate is more "small-world" than its randomized baseline, driven
by clustering 1.8× the random graph.

## A one-command summary

`stats` gives the degree summary and density in a single table, the
sanity check to run right after import:

```console
$ bloodgraph stats karate.bgraph
```

```
metric       value
-----------  -------------------
vertices     34
edges        78
mean_degree  4.588235294117647
max_degree   17
min_degree   1
isolated     0
density      0.13903743315508021
```

## Degree distributions

For heavy-tailed networks, the publication figure with the histogram and
log-log CCDF:

```console
$ bloodgraph degree-distribution ba.bgraph --svg -o dist.svg
$ bloodgraph powerlaw-fit ba.bgraph
```

```
metric   value
-------  -------------------
gamma    2.4754583311923355
d_min    2
n_tail   200
ks_stat  0.02202778245918402
```

See [Visualizing](visualize.md) for what the figure looks like.

!!! warning "Exactness has a price"
    `diameter --exact` and `average-path-length` are all-pairs BFS, O(n·m). On big graphs start with `diameter --approximate`, or check
    `plan` first ([scale](scale.md)).
