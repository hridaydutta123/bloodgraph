#!/usr/bin/env python3
"""One library, one graph, one algorithm, in its own process.

usage: scale_worker.py kernel LIB GRAPH.bgraph ALGO THREADS OUT.npy
       scale_worker.py job    LIB EDGES.tsv    ALGO THREADS

kernel: the graph is already in memory; only the algorithm call is timed
        (best of up to 3). The result is written to OUT.npy for checking.
job:    read the text edge list, run the algorithm, exit. The driver times
        the whole process.
Prints one JSON line.
"""
import json
import os
import sys
import time

import numpy as np

SOURCES = 16  # betweenness samples


def load_bgraph(path):
    raw = np.memmap(path, dtype=np.uint8, mode="r")
    n, m = (int(x) for x in np.frombuffer(raw[8:24], "<u8"))
    base = 32 + 8 * (n + 1)
    off = np.frombuffer(raw[32:base], "<u8").astype(np.int64)
    dst = np.frombuffer(raw[base:base + 4 * m], "<u4").astype(np.int64)
    src = np.repeat(np.arange(n, dtype=np.int64), np.diff(off))
    keep = src < dst
    return n, src[keep], dst[keep]


def read_text(path):
    import pandas as pd
    e = pd.read_csv(path, sep="\t", comment="#", header=None, dtype=np.int64,
                    engine="c").to_numpy()
    return int(e.max()) + 1, e[:, 0], e[:, 1]


# Each adapter: build(n, src, dst, algo) -> graph; run(graph, algo) -> callable.
# A kernel returns the library's native result; result() turns it into numpy.

def igraph_lib(n, src, dst, algo, t):
    import igraph as ig
    g = ig.Graph(n=n, edges=np.column_stack((src, dst)))
    stride = n // SOURCES
    fns = {
        "pagerank": lambda: g.pagerank(damping=0.85),
        "components": lambda: g.connected_components().membership,
        "kcore": lambda: g.coreness(),
        "triangles": lambda: g.transitivity_undirected(),
        "louvain": lambda: g.community_multilevel().membership,
        "betweenness": lambda: g.betweenness(sources=[i * stride for i in range(SOURCES)]),
    }
    return fns[algo], np.asarray


def networkit_lib(n, src, dst, algo, t):
    import networkit as nk
    nk.setNumberOfThreads(t)
    g = nk.GraphFromCoo((src, dst), n=n, directed=False)
    nk.setLogLevel("ERROR")
    deg = None
    if algo == "triangles":
        g.sortEdges()

    def go(a):
        a.run()
        return a

    def pr():
        a = nk.centrality.PageRank(g, damp=0.85, tol=1e-8, normalized=False,
                                   distributeSinks=nk.centrality.SinkHandling.DistributeSinks)
        a.norm = nk.centrality.Norm.l1norm
        return go(a)

    fns = {
        "pagerank": pr,
        "components": lambda: go(nk.components.ParallelConnectedComponents(g)),
        "kcore": lambda: go(nk.centrality.CoreDecomposition(g)),
        "triangles": lambda: go(nk.centrality.LocalClusteringCoefficient(g, True)),
        "louvain": lambda: go(nk.community.PLM(g, True)),
        "betweenness": lambda: go(nk.centrality.EstimateBetweenness(g, SOURCES, False, t > 1)),
    }

    def result(a):
        if algo in ("components", "louvain"):
            return np.asarray(a.getPartition().getVector())
        s = np.asarray(a.scores())
        return s
    return fns[algo], result


def graphtool_lib(n, src, dst, algo, t):
    import graph_tool.all as gt
    gt.openmp_set_num_threads(t)
    g = gt.Graph(directed=False)
    g.add_vertex(n)
    g.add_edge_list(np.column_stack((src, dst)))
    stride = n // SOURCES
    fns = {
        "pagerank": lambda: gt.pagerank(g, damping=0.85, epsilon=1e-8).a,
        "components": lambda: gt.label_components(g)[0].a,
        "kcore": lambda: gt.kcore_decomposition(g).a,
        "triangles": lambda: gt.global_clustering(g)[0],
        "betweenness": lambda: gt.betweenness(
            g, pivots=np.arange(SOURCES) * stride, norm=False)[0].a,
    }
    return fns[algo], np.asarray


def rustworkx_lib(n, src, dst, algo, t):
    import rustworkx as rx
    edges = list(zip(src.tolist(), dst.tolist()))
    if algo == "pagerank":  # directed graphs only
        g = rx.PyDiGraph()
        g.add_nodes_from(range(n))
        g.extend_from_edge_list(edges)
        g.extend_from_edge_list([(b, a) for a, b in edges])
    else:
        g = rx.PyGraph()
        g.add_nodes_from(range(n))
        g.extend_from_edge_list(edges)
    del edges

    def label(parts):
        out = np.zeros(n, dtype=np.int64)
        for i, c in enumerate(parts):
            out[list(c)] = i
        return out

    def dense(m):
        out = np.zeros(n)
        out[list(m.keys())] = list(m.values())
        return out
    fns = {
        "pagerank": lambda: rx.pagerank(g, alpha=0.85, tol=1e-8 / n, max_iter=200),
        "components": lambda: rx.connected_components(g),
        "kcore": lambda: rx.core_number(g),
        "triangles": lambda: rx.transitivity(g),
    }
    post = {"pagerank": dense, "components": label, "kcore": dense}.get(algo, np.asarray)
    return fns[algo], post


def networkx_lib(n, src, dst, algo, t):
    import networkx as nx
    g = nx.Graph()
    g.add_nodes_from(range(n))
    g.add_edges_from(zip(src.tolist(), dst.tolist()))

    def label(parts):
        out = np.zeros(n, dtype=np.int64)
        for i, c in enumerate(parts):
            out[list(c)] = i
        return out

    def dense(m):
        return np.array([m[v] for v in range(n)], dtype=float)
    fns = {
        "pagerank": lambda: nx.pagerank(g, alpha=0.85, tol=1e-8 / n, max_iter=200),
        "components": lambda: list(nx.connected_components(g)),
        "kcore": lambda: nx.core_number(g),
        "triangles": lambda: nx.transitivity(g),
        "louvain": lambda: nx.community.louvain_communities(g, seed=1),
        "betweenness": lambda: nx.betweenness_centrality(g, k=SOURCES, normalized=False, seed=1),
    }
    post = {"components": label, "louvain": label, "triangles": np.asarray}.get(algo, dense)
    return fns[algo], post


def cugraph_lib(n, src, dst, algo, t):
    import rmm
    # a memory pool, as RAPIDS recommends; without one many calls take twice as long
    rmm.reinitialize(pool_allocator=True, initial_pool_size=int(float(os.environ.get("CUGRAPH_POOL_GB", 6.5)) * 2**30))
    import cudf
    import cugraph
    df = cudf.DataFrame({"s": src.astype(np.int32), "d": dst.astype(np.int32)})
    g = cugraph.Graph(directed=False)
    # cuGraph's rank precision follows the weight type. float32 is faster but does
    # not always converge at 1e-8, so both are run and the faster valid one counts.
    weight = {}
    if algo == "pagerank":
        df["w"] = np.ones(len(src), dtype=os.environ.get("CUGRAPH_FLOAT", "float64"))
        weight = {"weight": "w"}
    g.from_cudf_edgelist(df, source="s", destination="d", renumber=True, **weight)
    del df
    g.number_of_vertices()
    cugraph.weakly_connected_components(g)  # force CSR build before timing

    def col(name):
        def f(r):
            r = r[0] if isinstance(r, tuple) else r
            r = r.to_pandas()
            out = np.zeros(n, dtype=r[name].dtype)
            if algo in ("components", "louvain"):
                # vertices without edges are absent: give each its own label
                out = np.arange(n, dtype=np.int64) + int(r[name].max()) + 1
            out[r["vertex"].to_numpy()] = r[name].to_numpy()
            return out
        return f
    fns = {
        "pagerank": (lambda: cugraph.pagerank(g, alpha=0.85, tol=1e-8, max_iter=200), col("pagerank")),
        "components": (lambda: cugraph.weakly_connected_components(g), col("labels")),
        "kcore": (lambda: cugraph.core_number(g), col("core_number")),
        "triangles": (lambda: cugraph.triangle_count(g), col("counts")),
        "louvain": (lambda: cugraph.louvain(g), col("partition")),
        "betweenness": (lambda: cugraph.betweenness_centrality(g, k=SOURCES, normalized=False, seed=1),
                        col("betweenness_centrality")),
    }
    return fns[algo]


LIBS = {"igraph": igraph_lib, "networkit": networkit_lib, "graph-tool": graphtool_lib,
        "rustworkx": rustworkx_lib, "networkx": networkx_lib, "cugraph": cugraph_lib}


def main():
    mode, lib, path, algo, t = sys.argv[1:6]
    n, src, dst = (load_bgraph if mode == "kernel" else read_text)(path)
    fn, result = LIBS[lib](n, src, dst, algo, int(t))
    times, res = [], None
    for _ in range(3 if mode == "kernel" else 1):
        t0 = time.perf_counter()
        res = fn()
        times.append(time.perf_counter() - t0)
        if sum(times) > 60:
            break
    if mode == "kernel":
        np.save(sys.argv[6], result(res))
    print(json.dumps({"compute_s": min(times), "reps": len(times)}), flush=True)
    os._exit(0)  # skip teardown: freeing millions of Python objects is not the job


if __name__ == "__main__":
    main()
