---
description: "Per-vertex and per-edge importance scores."
---

# Centrality

All per-vertex commands sort descending; `--top N` truncates. Every
command supports `--format json` (fields: `vertex` + score).

## `degree`

```
degree <g.bgraph> [--top N] [--centrality] [--model in]
```

Plain degree by default; `--centrality` normalizes by (n−1).
`--model in` reports in-degree on digraphs.

**nx**: `G.degree(v)`, `nx.degree_centrality`.

```console
$ bloodgraph degree k.bgraph --top 4 --centrality
vertex  degree_centrality
------  -------------------
33      0.5151515151515151
0       0.48484848484848486
32      0.36363636363636365
2       0.30303030303030304
```

## `strength`

```
strength <g.bgraph> [--top N]
```

Sum of incident weights (the weighted degree). **nx**: `G.degree(v, weight='weight')`.

## `pagerank`

```
pagerank <g.bgraph> [--top N] [--weighted] [--threads K]
         [--from A,B,... [--from-weights 3,1,...]]
```

Power iteration, damping 0.85, L1 tolerance 1e-8, max 200 iterations.
Complexity O(iter·m); `--threads` switches to the parallel kernel.
**nx**: `nx.pagerank(G, alpha=0.85)`.

```console
$ bloodgraph pagerank k.bgraph --top 3
vertex  pagerank
------  -------------------
33      0.10091918229800931
0       0.0969972853799119
32      0.07169322593964687
```

`--from` gives **personalized PageRank**: importance as seen from the vertices you name, instead of
from everywhere. Use it to find what is close and well connected to a few known vertices.
`--from-weights` makes some of them count more. Vertices they cannot reach score 0.
**nx**: `nx.pagerank(G, personalization={...})`. In Python: `g.pagerank(personalization=[33, 5])`,
or `{33: 3, 5: 1}` with weights.

```console
$ bloodgraph pagerank k.bgraph --from 16 --top 3
vertex  pagerank
------  -------------------
16      0.20955455793070102
5       0.14012837156979946
6       0.14012837145468618
```

## `hits`

```
hits <g.bgraph> [--top N]
```

Hub and authority scores per vertex, iterated until they settle. Each score
vector has length 1; `nx.hits` scales the same vectors to sum to 1. **nx**: `nx.hits`.

```console
$ bloodgraph hits k.bgraph --top 3
vertex  hub                 authority
------  ------------------  -------------------
33      0.373363470295235   0.3733634703034987
0       0.3554914445166225  0.35549144451806036
2       0.3171925044841137  0.31719250448366293
```

## `betweenness`

```
betweenness <g.bgraph> [--samples N] [--exact] [--weighted]
```

Brandes' algorithm.

- default: sampled from `--samples N` sources (approximate, O(N·m))
- `--exact`: all sources, O(n·m)
- `--weighted`: Dijkstra shortest paths on the weight column. Paths whose lengths
  differ only by floating-point rounding (0.1 + 0.2 and 0.3) count as equal

**nx**: `nx.betweenness_centrality(..., weight='weight' if --weighted)`.

```console
$ bloodgraph betweenness k.bgraph --exact --top 3
vertex  betweenness
------  ------------------
0       231.0714285714286
33      160.55158730158732
32      76.6904761904762
```

(Raw Brandes accumulation, unnormalized, matching the standard
unnormalized convention.)

## `edge-betweenness`

```
edge-betweenness <g.bgraph> [--top N]
```

Per-edge shortest-path scores (Girvan–Newman). **nx**:
`nx.edge_betweenness_centrality(G, normalized=False)`.

## `closeness` / `closeness-weighted`

```
closeness <g.bgraph> [--top N]
closeness-weighted <g.bgraph> [--top N]
```

Unweighted BFS / weighted Dijkstra closeness; Wasserman–Faust scaling for
disconnected graphs. On a directed graph, distances are measured *to* the
vertex, along incoming arcs, as in NetworkX. **nx**: `nx.closeness_centrality` (weighted
variant: `distance='weight'`).

## `harmonic`

```
harmonic <g.bgraph> [--top N] [--weighted]
```

Harmonic centrality, finite on disconnected graphs. Directed graphs use
distances to the vertex, as `closeness` does. **nx**:
`nx.harmonic_centrality`.

## `eigenvector`

```
eigenvector <g.bgraph> [--top N]
```

Restarted Arnoldi iteration, to 1e-10 of the total score, scaled so the highest score
is 1; NetworkX scales the same scores to length 1. **nx**:
`nx.eigenvector_centrality`.

A directed graph without cycles has no single solution. The result is then the limit that NetworkX's
iteration moves towards: vertices where the longest paths end, scored by how many end there.

## `katz`

```
katz <g.bgraph> [--top N] [--weighted]
```

Attenuated walk centrality; alpha chosen below the spectral radius.
**nx**: `nx.katz_centrality`.

## `constraint`

```
constraint <g.bgraph> [--top N] [--weighted]
```

Burt's structural-hole constraint. Validated to machine precision against
NetworkX in the weighted case (1.7e-16). **nx**:
`nx.constraint`.

## `average-neighbor-degree`

```
average-neighbor-degree <g.bgraph> [--top N]
```

knn(v): mean degree of v's neighbors. **nx**:
`nx.average_neighbor_degree`.
