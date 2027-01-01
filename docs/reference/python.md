---
description: "Every function of the Python package."
---

# Python

```python
import bloodgraph as bg
```

Most functions take `threads=1`. Vertices are your own objects, or for files the names and numbers in the file.

## Make a graph

| Call | What it does |
|---|---|
| `bg.from_networkx(G, weight=None)` | Converts a NetworkX graph. `weight` names the edge attribute to keep. |
| `bg.read(path, directed=False, weighted=False, compact=True, threads=1)` | Opens a `.bgraph` file, or imports an edge list, GraphML, Pajek, DOT or JSON file. |
| `bg.Graph(edges, nodes=(), directed=False)` | From pairs, or triples with a weight. `nodes` adds vertices without edges. |
| `g.save(path)` | Writes `.bgraph`, `.graphml`, `.net`, `.dot`, `.json` or `.csv`. |
| `len(g)`, `g.directed`, `g.weighted`, `g.path` | Number of vertices, kind of graph, and its file. |
| `g.close()`, `with bg.read(...) as g:` | Frees the memory. Otherwise it is freed with the object. |

## Centrality

All return `{vertex: score}`.

| Call | Notes |
|---|---|
| `g.degree()`, `g.in_degree()`, `g.degree_centrality()` | Outgoing links on directed graphs, incoming links, or the share of all other vertices. |
| `g.pagerank(personalization=None, weighted=False, threads=1, deterministic=False)` | `personalization` is a list of vertices, or `{vertex: weight}`. |
| `g.betweenness(weighted=False, samples=None, threads=1, deterministic=False)` | Exact, or estimated from `samples` start vertices. Not normalized. |
| `g.closeness(weighted=False, threads=1)` | |
| `g.harmonic(weighted=False, threads=1)` | |
| `g.eigenvector(threads=1)`, `g.katz(threads=1)` | The highest score is 1. |
| `g.hits(threads=1)` | A pair: hubs and authorities. |

## Structure

| Call | Returns |
|---|---|
| `g.core_numbers(threads=1)` | `{vertex: k}` |
| `g.truss_numbers(threads=1)` | `{(a, b): k}` for every edge |
| `g.k_truss(k, threads=1)` | a new `Graph` |
| `g.components(threads=1)` | `{"components": count, "largest": size}` |
| `g.component_sets(threads=1)` | a list of sets, largest first |
| `g.triangles(threads=1)`, `g.vertex_triangles(threads=1)` | the total, or `{vertex: count}` |
| `g.clustering(threads=1)`, `g.average_clustering(threads=1)`, `g.transitivity(threads=1)` | `{vertex: value}`, their mean, or the global value |
| `g.reciprocity(threads=1)`, `g.density()`, `g.diameter()` | a number |
| `g.distances(source, threads=1)` | `{vertex: steps}` for every vertex it can reach |
| `g.reachable(source, threads=1)` | a set |
| `g.shortest_path(source, target)` | a list of vertices, or `None` |
| `g.dijkstra(source, threads=1)` | `{vertex: weighted distance}` |
| `g.max_flow(source, target)` | the largest flow, on a directed graph |
| `g.mst()` | `{"total_weight": w, "tree_edges": m}` |
| `g.radius()`, `g.average_path_length()`, `g.wiener_index()`, `g.spectral_radius()` | a number, on a connected graph where it needs one |
| `g.eccentricity()` | `{vertex: farthest distance}` |
| `g.center()`, `g.periphery()` | a list of vertices |
| `g.small_world()` | `{"sigma": ..., "clustering": ..., "clustering_ER": ..., "path_length": ..., "path_ER": ...}` |
| `g.efficiency()` | `{"global_efficiency": ..., "local_efficiency_mean": ...}` |
| `g.efficiency_per_vertex()` | `{vertex: local efficiency}` |
| `g.neighbors(v)` | a list of vertices |
| `g.edges()` | every edge once, as `(source, target)` pairs |
| `g.strong_components()` | how many strongly connected components |
| `g.has_cycle()` | true or false |
| `g.articulation()` | the vertices whose removal disconnects the graph |
| `g.bridges()` | the edges whose removal disconnects them, as pairs |
| `g.layout(threads=1, deterministic=False)` | `{vertex: (x, y)}` for drawing |
| `g.strength()` | `{vertex: the sum of its edge weights}` |
| `g.average_neighbor_degree()` | `{vertex: the mean degree of its neighbors}` |
| `g.constraint()` | `{vertex: Burt's constraint}` |
| `g.assortativity()` | the correlation of the degrees at the two ends of an edge |
| `g.rich_club()` | `{k: the density among vertices of degree >= k}` |
| `g.degree_distribution()` | `{degree: how many vertices have it}` |
| `g.powerlaw_fit()` | `{"gamma": ..., "d_min": ..., "n_tail": ..., "ks_stat": ...}` |
| `g.dyad_census()` | `{"mutual": ..., "asymmetric": ..., "null": ...}` on a directed graph |
| `g.triad_census()` | `{triad: count}`, the 16 MAN types, on a directed graph |
| `g.coloring()` | `{vertex: color}`, greedy first-fit, proper by construction |
| `g.independent_set()` | a maximal independent set |
| `g.matching()` | a maximal matching, as `(source, target)` pairs |
| `g.vertex_cover()` | a vertex cover at most twice the optimum |
| `g.bipartite()` | true if the vertices split into two sides with edges only across |
| `g.conductance(threads=1)` | `{community: its conductance}` |
| `g.coverage(threads=1)` | the fraction of edges that stay inside communities |
| `g.modularity_score(per_community=False, threads=1)` | `{"modularity_q": ..., "num_communities": ...}`, with `"communities"` rows too when `per_community=True` |
| `g.link_score(v, w)` | `{"common_neighbors": ..., "jaccard": ..., "adamic_adar": ..., "resource_allocation": ..., "preferential_attachment": ...}` for one pair |
| `g.robustness(strategy="degree", threads=1, deterministic=False)` | a list of `{"removed_pct": ..., "lcc_fraction": ...}` rows; `strategy` is `"betweenness"` or `"random"` too |

## New graphs

| Call | Returns |
|---|---|
| `g.filter(min_degree=1)` | a new `Graph` without the vertices that had fewer than `min_degree` neighbors |
| `g.sample(vertices, seed=None)` | a new `Graph` with `vertices` of this one, picked at random; `seed` fixes the pick |
| `bg.Graph.generate(nodes, m=None, model=None, prob=None, probability_in=None, probability_out=None, blocks=None, seed=None)` | a new `Graph` from a generative model: barabasi-albert (the default), erdos-renyi, watts-strogatz, sbm, configuration, complete, star, grid or random-regular |

Derived graphs keep the engine's own numbering; `list(a_graph)` names every vertex.

## Communities

| Call | Returns |
|---|---|
| `g.communities(algorithm="louvain", restarts=1, threads=1, deterministic=False)` | A list of sets, largest first. Also `"label-prop"` and `"greedy"`. With `restarts` above 1, louvain runs again from differently shuffled local moves and the best partition wins. |

## Figures

`g.plot(kind, save=None, ...)` draws [18 kinds of figures](../gallery.md) as PDF or SVG.

## Everything else

`g.run(command, *args, **options)` runs [any command](index.md) and returns its rows as dictionaries.
`g.run("kcore", top=5, threads=8)` is `bloodgraph kcore g --top 5 --threads 8`. Write `from_` for `--from`.
Vertices in these rows are numbered in the order they were added, or named as in the file.

Errors are `bloodgraph.BloodGraphError`, with the reason as text. A vertex that is not in the graph is a `KeyError`.
