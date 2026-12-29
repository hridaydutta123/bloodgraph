---
description: "Reproduce the NetworkX comparison yourself, command by command."
---

# Tutorial: parity with NetworkX

BloodGraph's implementations are validated **against NetworkX
numerically**, in CI, on every push. This tutorial shows how to build the
same check yourself, useful when you're wrapping BloodGraph in Python
tooling and want proof the numbers line up.

## The idea

1. Load the same graph in both tools (export → `nx.node_link_graph`).
2. Run the same algorithm.
3. Compare within a stated tolerance.

## Worked example: PageRank

```console
$ bloodgraph import karate.csv -o k.bgraph
$ bloodgraph pagerank k.bgraph --format json --top 34 > bg.json
```

```python
import json, networkx as nx

bg = {r["vertex"]: r["pagerank"] for r in json.load(open("bg.json"))}
G = nx.read_edgelist("karate.csv", delimiter=",", nodetype=int)
nx_pr = nx.pagerank(G, tol=1e-10, max_iter=200)

err = max(abs(bg[v] - nx_pr[v]) for v in bg)
print("max abs error:", err)          # ~1e-8 (both converge to L1 tol)
```

## What's pinned, and how tightly

These are run automatically by `bench/crosscheck.py` and
`bench/karate_check.py` on every push:

| Algorithm | Agreement | Graph |
|---|---|---|
| triangles, clustering, components, k-core | exact | 2k-node BA |
| pagerank | ~1e-8 (L1 tol) | 2k-node BA |
| betweenness (exact) | ~1e-14 | Karate |
| weighted betweenness | 2.8e-14 | weighted Karate |
| constraint (weighted) | 1.7e-16 | Karate |
| diameter / radius / center / periphery | exact sets | Karate |
| wiener-index | exact (1351) | Karate |
| triad census | exact, all 16 types | random digraph |
| Louvain communities | modularity 0.4198 (heuristic; labels may differ) | Karate |
| greedy modularity (CNM) | identical sets, same Q | Karate |
| density, assortativity, reciprocity | ~1e-12 | 2k-node BA |
| SBM block recovery | exact vs planted | SBM |

## Reproduce the harness

```console
$ pip install networkx numpy scipy python-igraph
$ python3 bench/crosscheck.py
cross-check OK: n=2000 m=15980 — ... all match NetworkX
$ python3 bench/karate_check.py
```

Both scripts import the CSV fixture through the CLI (exercising the
importer), parse the `.bgraph` header independently with `struct`, and
fail loudly on any drift.

## Why this matters for you

- **A NetworkX equivalent is documented for every command**; see the
  [reference](../reference/index.md).
- Where a command is an *alias* (e.g. `transitivity` = global clustering,
  matching `nx.transitivity`), the reference says so.
- Where conventions could diverge (weighted distance vs weight), the
  reference states BloodGraph's convention explicitly.
- Tolerances are stated, not vibes: "~1e-8" means *the page has a CI
  job that fails at 1e-7*.

## Gotchas when comparing

- **Sampling vs exact**: `betweenness` without `--exact` samples; NetworkX
  is exact by default. Pass `--exact` to compare.
- **Convergence**: iterative scores agree to each tool's tolerance, not
  bit-for-bit; compare max-error rather than equality.
- **Community tie-breaking**: CNM partitions can differ in *listing
  order* across implementations with equal Q; compare Q or the community
  *sets* (as the harness does).
