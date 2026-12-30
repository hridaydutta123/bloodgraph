---
description: "How weights change what every metric means."
---

# Tutorial: weighted networks

Weights change what every metric *means*. This tutorial uses a weighted
Karate Club fixture (Karate Club friendships rated 1–4, the classic
`karate_weighted.csv`), and shows which commands consume weights and how.

## 1. Import with weights

The third CSV column is the weight. `--weights` makes sure that it is read:

```console
$ bloodgraph import karate_weighted.csv --weights -o kw.bgraph
imported: n=34 m=156 in 0 ms -> kw.bgraph
```

Sanity-check the weights landed: `strength` (weighted degree) should
differ from plain `degree`:

```console
$ bloodgraph strength kw.bgraph --top 3
```

```
vertex  strength
------  --------
0       85.0
33      65.0
2       46.0
```

## 2. Weighted analyses

| Command | What the weight means |
|---|---|
| `dijkstra` | distance = weight (larger = farther) |
| `max-flow` | weight = capacity |
| `mst` | weight = cost (minimize) |
| `closeness-weighted` | Dijkstra distances |
| `betweenness --weighted` | Dijkstra shortest paths |
| `harmonic --weighted` | Dijkstra distances |
| `katz --weighted` | weighted walk counts |
| `pagerank --weighted` | weight-propagated walks |
| `constraint --weighted` | weighted ties in Burt's model |
| `clustering --weighted-clustering` | weighted triangle closure |
| `bipartite-projection` | weight = sum of shared neighbors |

Two conventions to keep straight:

- **Distance semantics** (dijkstra, closeness, mst): bigger weight =
  costlier edge.
- **Capacity semantics** (max-flow): bigger weight = more flow.

## 3. Weighted distances

```console
$ bloodgraph dijkstra kw.bgraph --from 0 --top 5
```

```
vertex  distance
------  --------
0       0.0
1       2.0
2       6.0
...
```

## 4. Weighted flow

```console
$ bloodgraph max-flow kw.bgraph --from 0 --to 33
```

```
metric            value
----------------  -----
max_flow          11.0
source_side_size  33
```

## 5. Community quality

Community detection, modularity and conductance look at which vertices are
connected and ignore the weights:

```console
$ bloodgraph modularity-score kw.bgraph
$ bloodgraph conductance kw.bgraph
```

## 6. Validate against NetworkX

The weighted implementations are pinned to NetworkX in the acceptance
harness: weighted betweenness agrees to 2.8e-14, weighted constraint to
1.7e-16. Reproduce it yourself:

```console
$ bloodgraph export kw.bgraph -o kw.json
$ python3 -c "
import networkx as nx, json
G = nx.node_link_graph(json.load(open('kw.json')))
import math
nx_bc = nx.betweenness_centrality(G, weight='weight')
print(max(nx_bc.values()))
"
```

The full parity story: [Parity with NetworkX](networkx-parity.md).
