---
description: "The same analyses, line by line: what to change in your NetworkX code, and what to watch for."
---

# Coming from NetworkX

Keep building your graph in NetworkX. Hand it over for the slow parts:

```python
import networkx as nx
import bloodgraph as bg

G = nx.karate_club_graph()
g = bg.from_networkx(G)            # weight="weight" keeps edge weights
scores = g.pagerank(threads=8)     # {vertex: score}
```

For large files, skip NetworkX: `g = bg.read("edges.txt")` reads millions of edges per second.

## The same call in both

Every line of this table runs in our tests, and both sides must give the same answer.

| NetworkX | BloodGraph |
|---|---|
| `nx.pagerank(G, weight=None)` | `g.pagerank()` |
| `nx.pagerank(G)` | `g.pagerank(weighted=True)` |
| `nx.pagerank(G, personalization={0: 1, 5: 3}, weight=None)` | `g.pagerank(personalization={0: 1, 5: 3})` |
| `nx.betweenness_centrality(G, normalized=False)` | `g.betweenness()` |
| `nx.betweenness_centrality(G, normalized=False, weight="weight")` | `g.betweenness(weighted=True)` |
| `nx.closeness_centrality(G)` | `g.closeness()` |
| `nx.closeness_centrality(G, distance="weight")` | `g.closeness(weighted=True)` |
| `nx.harmonic_centrality(G)` | `g.harmonic()` |
| `nx.degree_centrality(G)` | `g.degree_centrality()` |
| `dict(G.degree())` | `g.degree()` |
| `nx.core_number(G)` | `g.core_numbers()` |
| `nx.k_truss(G, 4).number_of_nodes()` | `len(g.k_truss(4))` |
| `nx.triangles(G)` | `g.vertex_triangles()` |
| `nx.clustering(G)` | `g.clustering()` |
| `nx.average_clustering(G)` | `g.average_clustering()` |
| `nx.transitivity(G)` | `g.transitivity()` |
| `nx.density(G)` | `g.density()` |
| `nx.diameter(G)` | `g.diameter()` |
| `nx.number_connected_components(G)` | `g.components()["components"]` |
| `nx.single_source_shortest_path_length(G, 0)` | `g.distances(0)` |
| `nx.descendants(G, 0)` | `g.reachable(0)` |
| `len(nx.shortest_path(G, 0, 26))` | `len(g.shortest_path(0, 26))` |

## What is different

- **Weights are off by default.** NetworkX uses the `weight` attribute in `pagerank` without asking.
  Here you keep weights with `from_networkx(G, weight="weight")` and use them with `weighted=True`.
- **Betweenness is not divided** by the number of pairs, so compare with `normalized=False`.
- **Eigenvector, Katz and HITS scores** use another scale: the highest eigenvector and Katz score is 1.
  The order of the vertices is the same. Katz uses alpha = 0.85 / largest degree.
- **Communities** are sets of vertices, like in NetworkX, but Louvain is a heuristic: expect groups of the
  same quality, not the same groups. For one answer on every run, see
  [`deterministic=True`](../userguide/scale.md#the-same-answer-every-time).
- **One thread by default.** Pass `threads=8`, or the number of cores you have.
- **A graph does not change.** Edit the NetworkX graph and convert it again. A repeated edge counts once.
- **No attributes** besides one weight per edge. Your vertices can be any objects that work as dictionary keys.
- **No multigraphs.** Use `nx.Graph(G)` or `nx.DiGraph(G)` first.

## Not in the table?

`g.run()` gives access to [every command](../reference/index.md), as a list of rows:

```python
g.run("bridges")
g.run("max-flow", from_=0, to=33)
g.run("robustness", strategy="random")
```

There, vertices are numbered in the order of `G.nodes`. All functions: [Python reference](../reference/python.md).
What BloodGraph does not have, such as subgraph matching or changing graphs, is a good reason to keep both.
