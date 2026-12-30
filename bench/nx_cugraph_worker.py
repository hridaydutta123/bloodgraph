"""Time nx-cugraph the way NVIDIA's own benchmark does, one JSON line per algorithm.

usage: nx_cugraph_worker.py DIRECTED.bgraph UNDIRECTED.bgraph algo [algo ...]

Same calls and arguments as benchmarks/pytest-based/bench_algos.py in
rapidsai/nx-cugraph: the graph is already on the GPU, one warm-up run, and the
clock covers the call until its Python result exists. Set NXCG_POOL_GB to give
RAPIDS a memory pool.
"""
import json, os, sys, time
import numpy as np

import rmm
if os.environ.get("NXCG_POOL_GB"):
    rmm.reinitialize(pool_allocator=True, initial_pool_size=int(float(os.environ["NXCG_POOL_GB"]) * 2**30) // 256 * 256)
import cupy as cp
from rmm.allocators.cupy import rmm_cupy_allocator
cp.cuda.set_allocator(rmm_cupy_allocator)
import networkx as nx
import nx_cugraph as nxcg


def load(path, cls):
    raw = np.memmap(path, dtype=np.uint8, mode="r")
    n, m = (int(x) for x in np.frombuffer(raw[8:24], dtype="<u8"))
    off = np.frombuffer(raw[32:32 + 8 * (n + 1)], dtype="<u8")
    dst = np.frombuffer(raw[32 + 8 * (n + 1):32 + 8 * (n + 1) + 4 * m], dtype="<u4").astype(np.int32)
    src = np.repeat(np.arange(n, dtype=np.int32), np.diff(off).astype(np.int64))
    hub = int(np.argmax(np.diff(off) + (np.bincount(dst, minlength=n) if cls is nxcg.DiGraph else 0)))
    return cls.from_coo(n, cp.asarray(src), cp.asarray(dst)), hub


K = dict(backend="cugraph")


def swapped(G):
    """NVIDIA's personalization: each vertex gets the PageRank of one from the other half of the list."""
    v, x = zip(*nx.pagerank(G, **K).items())
    half = len(v) // 2
    return dict(zip(v, x[half:2 * half] + x[:half] + x[2 * half:]))


PERSONAL = {}
D = {  # on the directed graph
    "pagerank": lambda G, h: nx.pagerank(G, **K),
    "pagerank_personalized": lambda G, h: nx.pagerank(G, personalization=PERSONAL, **K),
    "hits": lambda G, h: nx.hits(G, normalized=True, **K),
    "eigenvector_centrality": lambda G, h: nx.eigenvector_centrality(G, max_iter=150, **K),
    "katz_centrality": lambda G, h: nx.katz_centrality(G, normalized=True, **K),
    "degree_centrality": lambda G, h: nx.degree_centrality(G, **K),
    "in_degree_centrality": lambda G, h: nx.in_degree_centrality(G, **K),
    "out_degree_centrality": lambda G, h: nx.out_degree_centrality(G, **K),
    "betweenness_centrality, k=10": lambda G, h: nx.betweenness_centrality(G, k=10, **K),
    "betweenness_centrality, k=100": lambda G, h: nx.betweenness_centrality(G, k=100, **K),
    "edge_betweenness_centrality, k=10": lambda G, h: nx.edge_betweenness_centrality(G, k=10, **K),
    "edge_betweenness_centrality, k=100": lambda G, h: nx.edge_betweenness_centrality(G, k=100, **K),
    "is_weakly_connected": lambda G, h: nx.is_weakly_connected(G, **K),
    "number_weakly_connected_components": lambda G, h: nx.number_weakly_connected_components(G, **K),
    "weakly_connected_components": lambda G, h: list(nx.weakly_connected_components(G, **K)),
    "overall_reciprocity": lambda G, h: nx.overall_reciprocity(G, **K),
    "single_source_shortest_path_length": lambda G, h: nx.single_source_shortest_path_length(G, h, **K),
    "descendants": lambda G, h: nx.descendants(G, h, **K),
    "bfs_layers": lambda G, h: list(nx.bfs_layers(G, h, **K)),
    "bfs_predecessors": lambda G, h: list(nx.bfs_predecessors(G, h, **K)),
}
U = {  # NVIDIA converts to undirected first, outside the clock
    "triangles": lambda G, h: nx.triangles(G, **K),
    "clustering": lambda G, h: nx.clustering(G, **K),
    "average_clustering": lambda G, h: nx.average_clustering(G, **K),
    "transitivity": lambda G, h: nx.transitivity(G, **K),
    "core_number": lambda G, h: nx.core_number(G, **K),
    "k_truss": lambda G, h: nx.k_truss(G, k=2, **K),
    "louvain_communities": lambda G, h: nx.community.louvain_communities(G, **K),
}


def main():
    directed, undirected, *algos = sys.argv[1:]
    graphs = {}
    for a in algos:
        side = "d" if a in D else "u"
        if side not in graphs:
            graphs.clear()  # one graph on the card at a time
            graphs[side] = load(directed if side == "d" else undirected, nxcg.DiGraph if side == "d" else nxcg.Graph)
        G, hub = graphs[side]
        f = (D if side == "d" else U)[a]
        print(json.dumps({"start": a}), flush=True)
        row = {"algo": a}
        try:
            if a == "pagerank_personalized":
                PERSONAL.update(swapped(G))
            times = []
            for i in range(4):
                t = time.perf_counter()
                r = f(G, hub)
                times.append(time.perf_counter() - t)
                if i == 0:
                    row["value"] = r if isinstance(r, (int, float, bool)) else f"{type(r).__name__}:{len(r)}"
                del r
                if i and sum(times) > 20:
                    break
            row["seconds"] = sorted(times[1:])[(len(times) - 1) // 2]
            row["runs"] = [round(x, 5) for x in times]
        except Exception as e:
            row["error"] = f"{type(e).__name__}: {str(e)[:160]}"
        print(json.dumps(row), flush=True)


if __name__ == "__main__":
    main()
