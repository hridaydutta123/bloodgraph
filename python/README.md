# bloodgraph

Fast network analysis from Python: PageRank, betweenness, communities, k-core,
triangles and [70+ more commands](https://hridaydutta123.github.io/bloodgraph/reference/).
Every result is [checked against NetworkX, igraph and SciPy](https://hridaydutta123.github.io/bloodgraph/correctness/).

```sh
pip install bloodgraph
```

```python
import networkx as nx
import bloodgraph as bg

g = bg.from_networkx(nx.karate_club_graph())
g.pagerank()           # {0: 0.0970, 1: 0.0529, ...}
g.communities()        # [{...}, {...}, ...]
g.triangles()          # 45

big = bg.read("edges.txt")               # imports SNAP, CSV, GraphML, Pajek, DOT, JSON
big.pagerank(threads=8)
big.run("robustness", strategy="random")  # any command, as rows
```

The first analysis loads the graph into a helper process. Later ones reuse it, so they start at
once. The memory is freed when the graph object goes away, or earlier if you ask:

```python
with bg.read("edges.txt") as big:
    big.pagerank(threads=8)
    big.core_numbers(threads=8)   # no second load
# or: big.close()
```

Figures for papers, as PDF or SVG ([gallery](https://hridaydutta123.github.io/bloodgraph/gallery/)):

```python
g.plot("network", "figure.pdf")
g.plot("degrees", "degrees.svg", width="column")
```

No dependencies. Python 3.8 or newer on:

| System | Processors |
|---|---|
| Linux, including Alpine | x86-64, ARM64 |
| macOS 15 or newer | Apple silicon, Intel |
| Windows | x86-64 |

Installing it also gives you the `bloodgraph` command.

## If the install fails

- **`externally-managed-environment`** (Ubuntu 24.04, Debian 12, Homebrew): the system's Python
  does not accept packages. Use a virtual environment:
  `python3 -m venv env && env/bin/pip install bloodgraph`. For the command only:
  `pipx install bloodgraph`.
- **`No matching distribution found`**: update pip (`python3 -m pip install --upgrade pip`), then
  check that your system is in the table above and your Python is 64-bit.

For large graphs, `bg.read` a file: building a graph from Python objects is limited by
Python's own speed.
