---
description: "A guided tour of a 100,000-node scale-free network, end to end."
---

# Tutorial: a guided tour of a 100k-node network

This tutorial walks a realistic scale-free network end to end, the same
tour as `examples/quickstart.sh` in the repo. Everything is seeded, so you
will reproduce these numbers exactly.

## 1. Generate the network

Barabási–Albert: 100k vertices, each new vertex attaching to 5 existing
ones. This is the standard "looks like a real social/web network"
fixture: hubs, small diameter, heavy-tailed degrees.

```console
$ bloodgraph generate --model barabasi-albert --nodes 100000 --m 5 --seed 42 -o net.bgraph
generated: n=100000 m=999970 in 139 ms -> net.bgraph
```

## 2. Overview

```console
$ bloodgraph info net.bgraph
$ bloodgraph stats net.bgraph
```

```
vertices     100000
edges        499985
mean_degree  9.9997
max_degree   1121
min_degree   5
isolated     0
density      4.99989999899999e-5
```

On BA you expect mean degree close to 2m = 10 and a max degree in the
hundreds; the tail (max 1121) is the preferential attachment doing its
job.

## 3. Who matters

```console
$ bloodgraph pagerank net.bgraph --top 5
```

```
vertex  pagerank
------  ---------------------
0       0.00095002509246046
6       0.0008216029823481426
4       0.0007839454438680946
1       0.0007533864591332551
2       0.0007448996782896672
```

```console
$ bloodgraph kcore net.bgraph --top 5
```

```
vertex  core
------  ----
0       5
1       5
2       5
3       5
4       5
```

PageRank concentrates on early vertices (they had the most rounds of
preferential attachment to accumulate links); k-core shows the dense
inner shell.

## 4. Communities

```console
$ bloodgraph communities net.bgraph --algorithm louvain
community  size
---------  -----
0          15823
1          15253
2          15633
3          11509
...

$ bloodgraph modularity-score net.bgraph
```

```
modularity_q     0.29197078750847677
num_communities  22
```

A random-ish BA graph has weak community structure: a couple of
dozen loose groups and a low Q. Compare that with the SBM
graph in [Generating networks](../userguide/generate.md), where the
planted blocks are recovered cleanly.

## 5. Look at it

```console
$ bloodgraph visualize net.bgraph -o net.html
```

Open `net.html` in a browser; 100k vertices render interactively.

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

- [Weighted networks](weighted.md), the same tour with edge weights.
- [Working at scale](../userguide/scale.md), which covers 1M vertices and the memory budget.
