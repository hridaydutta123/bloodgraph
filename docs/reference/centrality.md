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
```

Power iteration, damping 0.85, L1 tolerance 1e-8, max 200 iterations.
Complexity O(iter·m); `--threads` switches to the parallel kernel.
**nx**: `nx.pagerank(G, alpha=0.85)`.

```console
$ bloodgraph pagerank k.bgraph --top 3
vertex  pagerank
------  -------------------
33      0.1009191800291753
0       0.0969972878635877
32      0.07169322420013981
```

## `hits`

```
hits <g.bgraph> [--top N]
```

Hub and authority scores per vertex (power iteration). **nx**: `nx.hits`.

```console
$ bloodgraph hits k.bgraph --top 3
vertex  hub                  authority
------  -------------------  ------------------
0       0.30186026108926695  0.4595879916971408
```

## `betweenness`

```
betweenness <g.bgraph> [--samples N] [--exact] [--weighted]
```

Brandes' algorithm.

- default: sampled from `--samples N` sources (approximate, O(N·m))
- `--exact`: all sources, O(n·m)
- `--weighted`: Dijkstra shortest paths on the weight column

**nx**: `nx.betweenness_centrality(..., weight='weight' if --weighted)`.

```console
$ bloodgraph betweenness k.bgraph --exact --top 3
vertex  betweenness
------  ------------------
0       231.0714285714286
33      160.5515873015873
32      76.69047619047618
```

(Raw Brandes accumulation, unnormalized, matching the standard
unnormalized convention.)

## `edge-betweenness`

```
edge-betweenness <g.bgraph> [--top N]
```

Per-edge shortest-path scores (Girvan–Newman). **nx**:
`nx.edge_betweenness_centrality`.

## `closeness` / `closeness-weighted`

```
closeness <g.bgraph> [--top N]
closeness-weighted <g.bgraph> [--top N]
```

Unweighted BFS / weighted Dijkstra closeness; Wasserman–Faust scaling for
disconnected components. **nx**: `nx.closeness_centrality` (weighted
variant: `distance='weight'`).

## `harmonic`

```
harmonic <g.bgraph> [--top N] [--weighted]
```

Harmonic centrality, finite on disconnected graphs. **nx**:
`nx.harmonic_centrality`.

## `eigenvector`

```
eigenvector <g.bgraph> [--top N]
```

Power iteration on the adjacency (L1 tol 1e-8). **nx**:
`nx.eigenvector_centrality`.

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
