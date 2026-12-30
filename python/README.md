# bloodgraph

Fast network analysis from Python: PageRank, betweenness, communities, k-core,
triangles and [70+ more commands](https://hridaydutta123.github.io/bloodgraph/reference/).
Every result is [checked against NetworkX, igraph and SciPy](https://hridaydutta123.github.io/bloodgraph/correctness/).

```python
import networkx as nx
import bloodgraph as bg

g = bg.from_networkx(nx.karate_club_graph())
g.pagerank()           # {33: 0.1009, 0: 0.0970, ...}
g.communities()        # [{...}, {...}, ...]
g.triangles()          # 45

big = bg.read("edges.txt")               # imports SNAP, CSV, GraphML, Pajek, DOT, JSON
big.pagerank(threads=8)
big.run("robustness", strategy="random")  # any command, as rows
```

Install the `.whl` file from the [latest release](https://github.com/hridaydutta123/bloodgraph/releases/latest):

```sh
pip install ./bloodgraph-*.whl
```

No dependencies. Linux x86-64 with glibc 2.34 or newer (Ubuntu 22.04+, Debian 12+, RHEL 9+).
Installing it also gives you the `bloodgraph` command.

For large graphs, `bg.read` a file: building a graph from Python objects is limited by
Python's own speed.
