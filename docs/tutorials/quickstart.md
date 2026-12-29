# Tutorial: a guided tour of a 100k-node network

This tutorial walks a realistic scale-free network end to end — the same
tour as `examples/quickstart.sh` in the repo. Everything is seeded, so you
will reproduce these numbers exactly.

## 1. Generate the network

Barabási–Albert: 100k vertices, each new vertex attaching to 5 existing
ones. This is the standard "looks like a real social/web network"
fixture — hubs, small diameter, heavy-tailed degrees.

```console
$ bloodgraph generate --model barabasi-albert --nodes 100000 --m 5 --seed 42 -o net.bgraph
generated: n=100000 m=499990 in 60 ms -> net.bgraph
```

## 2. Overview

```console
$ bloodgraph info net.bgraph
$ bloodgraph stats net.bgraph
```

`stats` shows the degree summary — on BA you expect mean degree ≈ 2m = 10
and a max degree in the hundreds.

## 3. Who matters

```console
$ bloodgraph pagerank net.bgraph --top 5
$ bloodgraph kcore net.bgraph --top 5
```

PageRank concentrates on early vertices (they had 60 ms of preferential
attachment to accumulate links); k-core shows the dense inner shell.

## 4. Communities

```console
$ bloodgraph communities net.bgraph --algorithm louvain
community  size
---------  ----
...
$ bloodgraph modularity-score net.bgraph
```

## 5. Look at it

```console
$ bloodgraph visualize net.bgraph -o net.html
```

Open `net.html` in a browser — 100k vertices render interactively.

## 6. Hand off to Python

```console
$ bloodgraph export net.bgraph -o net.json
$ python3 -c "
import networkx as nx, json
G = nx.node_link_graph(json.load(open('net.json')))
print(nx.number_of_nodes(G), 'vertices ready for NetworkX')
"
```

## 7. Automate it

Everything above in one graph load:

```toml
graph = "net.bgraph"
format = "table"
top = 5
algorithms = ["pagerank", "kcore", "components", "communities"]
```

```console
$ bloodgraph run pipeline.toml
```

## Where next

- [Weighted networks](weighted.md) — the same tour with edge weights.
- [Working at scale](../userguide/scale.md) — 1M vertices and the memory budget.
