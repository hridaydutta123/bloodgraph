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

## Communities

| Call | Returns |
|---|---|
| `g.communities(algorithm="louvain", threads=1, deterministic=False)` | A list of sets, largest first. Also `"label-prop"` and `"greedy"`. |

## Figures

`g.plot(kind, save=None, ...)` draws [18 kinds of figures](../gallery.md) as PDF or SVG.

## Everything else

`g.run(command, *args, **options)` runs [any command](index.md) and returns its rows as dictionaries.
`g.run("kcore", top=5, threads=8)` is `bloodgraph kcore g --top 5 --threads 8`. Write `from_` for `--from`.
Vertices in these rows are numbered in the order they were added, or named as in the file.

Errors are `bloodgraph.BloodGraphError`, with the reason as text. A vertex that is not in the graph is a `KeyError`.
