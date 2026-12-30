---
description: "Paths, trees, flows and reachability."
---

# Paths & flows

`--from` and `--to` take the vertex names shown in the output.

## `shortest-path`

```
shortest-path <g.bgraph> --from V --to W
```

Hop distance plus the concrete path. **nx**:
`nx.shortest_path(G, v, w)`.

```console
$ bloodgraph shortest-path k.bgraph --from 0 --to 33
metric  value
------  ------------
length  2
path    0 -> 8 -> 33
```

## `bfs`

```
bfs <g.bgraph> --from V [--threads N]
```

Hops from one vertex to every vertex it can reach, following arcs. Unreachable vertices
are omitted. **nx**: `nx.single_source_shortest_path_length`.

```console
$ bloodgraph bfs k.bgraph --from 0 --format csv
vertex,distance
0,0
1,1
2,1
3,1
...
```

## `dijkstra`

```
dijkstra <g.bgraph> --from V [--to W]
```

Weighted distances from one source (weights = third CSV column at
import). `--to W` restricts output to one target. Unreachable vertices
are omitted. **nx**: `nx.single_source_dijkstra_path_length`.

```console
$ bloodgraph dijkstra kw.bgraph --from 0 --top 5
vertex  distance
------  --------
0       0.0
1       2.0
...
```

## `mst`

```
mst <g.bgraph>
```

Minimum spanning tree (Prim's algorithm). Reports total weight and edge
count; a disconnected graph gives the minimum spanning forest, one tree per
component. **nx**: `nx.minimum_spanning_tree`.

## `max-flow`

```
max-flow <g.bgraph> --from V --to W
```

Dinic's method, with weights as capacities. Reports flow value and the
minimum cut's source-side size. **nx**: `nx.maximum_flow_value` +
`nx.minimum_cut`.

```console
$ bloodgraph max-flow kw.bgraph --from 0 --to 33
metric            value
----------------  -----
max_flow          11.0
source_side_size  33
```

## `has-cycle`

```
has-cycle <g.bgraph>
```

Cycle detection, by Kahn's topological sort on directed graphs. `has_cycle` yes/no.
**nx**: `nx.is_directed_acyclic_graph` (inverted).

## `reachability`

```
reachability <g.bgraph>
```

Per-vertex count of reachable vertices (forward BFS per vertex, directed).
**nx**: `nx.descendants` count per vertex.

## `neighbors`

```
neighbors <g.bgraph> --from V
```

Adjacency listing for one vertex, ascending. **nx**:
`G.neighbors(v)`.

## `edges`

```
edges <g.bgraph> [--weighted]
```

Full arc listing (`from`, `to`, optional `weight`). The plumbing command
behind edge-level shell pipelines.
