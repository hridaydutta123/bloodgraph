"""Write docs/nx-cugraph.md from bench/results/nx_cugraph.jsonl.

usage: nx_cugraph_report.py
"""
import json, os

HERE = os.path.dirname(os.path.abspath(__file__))
ROWS = [json.loads(l) for l in open(os.path.join(HERE, "results", "nx_cugraph.jsonl"))]
NAMES = {"netscience": "netscience", "amazon0302": "amazon0302", "citpatents": "cit-Patents", "livejournal": "soc-LiveJournal1"}
TIE = 1.1  # closer than 10% counts as level


def show(s):
    return "–" if s is None else f"{s * 1e6:.0f} µs" if s < 1e-3 else f"{s * 1000:.1f} ms" if s < 0.1 else f"{s:.2f} s" if s < 100 else f"{s:,.0f} s"


def pick(graph):
    return [r for r in ROWS if r["graph"] == graph]


def verdict(r):
    a, b = r["bloodgraph"], r["nx_cugraph"]
    if a is None or b is None or r["algo"] == "katz_centrality":  # Katz: each side picks its own alpha
        return "–"
    x = b / a
    return "level" if 1 / TIE < x < TIE else f"**BloodGraph {x:.1f}×**" if x > 1 else f"GPU {1 / x:.1f}×"


def table(graph):
    out = ["| Algorithm | BloodGraph, CPU | nx-cugraph, RTX 4060 | Faster | NVIDIA's page, RTX 3090 | NetworkX, NVIDIA's page |", "|---|---|---|---|---|---|"]
    for r in pick(graph):
        gpu = show(r["nx_cugraph"]) if r["nx_cugraph"] is not None else r["why"]
        out.append(f"| {r['algo']} | {show(r['bloodgraph'])} | {gpu} | {verdict(r)} | {show(r['published_gpu'])} | {show(r['published_networkx'])} |")
    return "\n".join(out)


def tally(graph):
    v = [verdict(r) for r in pick(graph)]
    return sum("Blood" in x for x in v), v.count("level"), sum(x.startswith("GPU") for x in v)


TEXT = """---
description: "BloodGraph on NVIDIA's own nx-cugraph benchmark: same graphs, same calls, wins and losses."
---

# NVIDIA's nx-cugraph benchmark

NVIDIA publishes a [benchmark](https://docs.nvidia.com/cugraph/latest/nx_cugraph/benchmarks/) of
nx-cugraph, its GPU backend for NetworkX. We ran the same algorithms on the same four graphs, on
one desktop: BloodGraph on the CPU (Intel i7-14700, 28 threads) and nx-cugraph 26.10 on the GPU
(GeForce RTX 4060, 8 GB). NVIDIA [ended nx-cugraph](https://docs.nvidia.com/datascience/notices/rsn0066/)
with release 26.12; cuGraph itself continues.

**{win} wins for BloodGraph, {level} level, {loss} wins for the GPU.** The GPU is faster at most
single calls once the graph is in its memory. BloodGraph is ahead or level here:

| | BloodGraph, CPU | nx-cugraph, RTX 4060 |
|---|---|---|
| Louvain communities, LiveJournal | **4.8 s**, modularity **0.764** | 30.0 s, modularity 0.743 |
| Louvain communities, cit-Patents | **3.0 s**, modularity **0.833** | 7.5 s, modularity 0.812 |
| k-core, LiveJournal | **0.72 s** | 1.59 s |
| Connected components, LiveJournal | **0.29 s** | 0.65 s |
| Text file to PageRank, amazon0302 | **0.15 s** | 2.1 s |
| Text file to PageRank, cit-Patents | **2.5 s** | 3.2 s |
| Text file to PageRank, LiveJournal | 3.4 s | 3.4 s |
| Betweenness, k=100, LiveJournal | **28.6 s** | out of memory (8 GB) |

## PageRank: check the accuracy

nx-cugraph follows NetworkX's stopping rule, which gets looser as the graph grows. With default
settings, as in NVIDIA's benchmark, it stops early on these graphs:

| | Time | Total error | True top 100 found |
|---|---|---|---|
| cit-Patents, BloodGraph | 0.74 s | 0.000000002 | **100** |
| cit-Patents, nx-cugraph, default | 0.42 s | 0.19 | 21 |
| cit-Patents, nx-cugraph, tight tolerance | **0.44 s** | 0.00000007 | 100 |
| LiveJournal, BloodGraph | 1.63 s | 0.00000003 | **100** |
| LiveJournal, nx-cugraph, default | 0.74 s | 0.33 | 52 |
| LiveJournal, nx-cugraph, tight tolerance | **0.98 s** | 0.0000001 | 100 |

This is a setting, not a bug: pass a smaller `tol`. The GPU stays faster.

## How it was measured

- As NVIDIA does: one warm-up, then the time from the Python call until its Python result exists.
  We take the median of the next three runs (two for calls over about 7 seconds).
- The GPU has the graph in memory already. BloodGraph starts and reads its file on every call.
- nx-cugraph ran with and without a memory pool, except on LiveJournal (pool only). The faster counts.
- Self-loops are removed, for both sides. Less than 10% apart counts as level.
- Louvain, PageRank and HITS run with each library's default settings. Katz is not counted: each
  side picks its own alpha. Eigenvector on cit-Patents is left out: that graph has no cycles, so
  it has no such scores.
- NVIDIA's own figures are from another machine (Xeon w9-3495X, RTX 3090) and nx-cugraph 25.02.
- Not in BloodGraph: personalized PageRank, k-truss, sampled edge betweenness, ego graphs.
- Scripts: `bench/nx_cugraph_*`. Data: `bench/results/nx_cugraph.jsonl`.
"""

if __name__ == "__main__":
    t = [tally(g) for g in NAMES]
    win, level, loss = (sum(x[i] for x in t) for i in range(3))
    text = TEXT.format(win=win, level=level, loss=loss)
    for g in reversed(NAMES):
        text += "\n## {}\n\nBloodGraph {}, level {}, GPU {}.\n\n{}\n".format(NAMES[g], *tally(g), table(g))
    open(os.path.join(HERE, "..", "docs", "nx-cugraph.md"), "w").write(text)
    print(win, level, loss, t)
