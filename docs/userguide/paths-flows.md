---
description: "Shortest paths, spanning trees, maximum flow and cuts."
---

# Paths, flows & connectivity

*Routing through the network*: shortest paths, spanning trees, flows,
cycles, and what survives when vertices fail.

## Shortest paths

```console
$ bloodgraph shortest-path karate.bgraph --from 0 --to 33
```

```
metric  value
------  ------------
length  2
path    0 -> 8 -> 33
```

- `shortest-path --from V --to W`: hop distance and the actual path.
- `dijkstra --from V`: weighted distances from one source (weights are
  the third CSV column at import; `--to W` restricts to one target).
- `eccentricity`, `diameter`, `average-path-length`: the network-wide
  view lives in [Structure & distances](structure.md).

## Minimum spanning tree

```console
$ bloodgraph mst weighted.bgraph
```

```
metric        value
--------      -----
total_weight  71.0
```

Prim's algorithm; on a disconnected graph it forests. With `export`, the
MST can be written back out as its own graph for further analysis.

## Maximum flow

```console
$ bloodgraph max-flow transport.bgraph --from 0 --to 33
```

```
metric            value
----------------  -----
max_flow          11.0
source_side_size  33
```

Edmonds–Karp with the third CSV column as arc capacities. The
`source_side_size` row is the minimum cut's source side, the bottleneck
set. Weights double as capacities here.

## Cycles and reachability (directed graphs)

```console
$ bloodgraph has-cycle deps.bgraph        # dependency-graph sanity check
$ bloodgraph reachability deps.bgraph     # per-vertex reachable counts
```

`has-cycle` is Kahn's algorithm, the standard "is my dependency graph
circular?" gate for CI pipelines. `reachability` counts what each vertex
can influence downstream.

## Fragility

| Command | Question it answers |
|---|---|
| `articulation` | which single vertices split the network? |
| `bridges` | which single edges split it? |
| `robustness` | how fast does the largest component collapse under hub removal? |

```console
$ bloodgraph articulation karate.bgraph
```

```
vertex  articulation
------  ------------
0       yes
```

Vertex 0 is the bridge between Karate's two factions; remove it and the
graph falls apart. See [Robustness](robustness.md) for the full
failure-curves story.
