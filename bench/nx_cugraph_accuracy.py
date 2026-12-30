"""How accurate are the iterative scores, and what does equal accuracy cost?

usage: nx_cugraph_accuracy.py gpu|ours DIRECTED.bgraph [algo ...]

For PageRank, HITS and eigenvector centrality this prints the time of a call and the
error of its answer, measured the same way for both sides, without either library:
apply the defining equation once more and see how far the scores move, as a share of
their total. `gpu` runs nx-cugraph with its default tolerance, then with smaller ones.
"""
import json, sys, time
import numpy as np
from graph_error import Reference, load_bgraph

side, path, *only = sys.argv[1:]
n, off, dst = load_bgraph(path)
ERROR = Reference(n, off, dst).error


def report(algo, label, call):
    if only and algo not in only:
        return
    try:
        times = []
        for i in range(4):
            t = time.perf_counter()
            r = call()
            times.append(time.perf_counter() - t)
            if i and sum(times) > 15:
                break
        r = r[0] if algo == "hits" else r
        x = np.fromiter((r[k] for k in range(n)) if side == "gpu" else r.values(), float, n)
        row = {"seconds": sorted(times[1:])[(len(times) - 1) // 2], "error": ERROR(algo, x)}
    except Exception as e:
        row = {"failed": f"{type(e).__name__}: {str(e)[:80]}"}
    print(json.dumps({"algo": algo, "who": label, **row}), flush=True)


if side == "ours":
    import bloodgraph as bg
    g = bg.read(path)
    report("pagerank", "bloodgraph", lambda: g.pagerank(threads=28))
    report("hits", "bloodgraph", lambda: g.hits(threads=28))
    report("eigenvector_centrality", "bloodgraph", lambda: g.eigenvector(threads=28))
else:
    import rmm
    rmm.reinitialize(pool_allocator=True, initial_pool_size=6 * 2**30)
    import cupy as cp, networkx as nx, nx_cugraph as nxcg
    G = nxcg.DiGraph.from_coo(n, cp.asarray(np.repeat(np.arange(n, dtype=np.int32), np.diff(off))), cp.asarray(dst))
    K = dict(backend="cugraph")
    report("pagerank", "default", lambda: nx.pagerank(G, **K))
    for s in (1e-6, 1e-8):
        report("pagerank", f"tol={s:g}/n", lambda: nx.pagerank(G, tol=s / n, max_iter=1000, **K))
    report("hits", "default", lambda: nx.hits(G, **K))
    for s in (1e-10, 1e-12):
        report("hits", f"tol={s:g}", lambda: nx.hits(G, tol=s, max_iter=10000, **K))
    report("eigenvector_centrality", "default", lambda: nx.eigenvector_centrality(G, max_iter=150, **K))
    for s in (1e-8, 1e-10):
        report("eigenvector_centrality", f"tol={s:g}/n", lambda: nx.eigenvector_centrality(G, tol=s / n, max_iter=10000, **K))
