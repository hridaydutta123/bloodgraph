"""BloodGraph's side of NVIDIA's nx-cugraph benchmark, one JSON line per algorithm.

usage: nx_cugraph_ours.py DIRECTED.bgraph UNDIRECTED.bgraph THREADS [algo ...]

Timed like nx_cugraph_worker.py: one warm-up, then the median of three calls,
each from the Python call until its Python result exists. Every call also starts
the engine and reads the graph file, which the GPU side has already loaded.
"""
import json, sys, time
import bloodgraph as bg

directed, undirected, threads, *only = sys.argv[1:]
T = dict(threads=int(threads))
D, U = bg.read(directed), bg.read(undirected)


def hub():
    """The vertex with most in- plus out-arcs, as NVIDIA picks it."""
    total = D.degree()
    for r in D.run("degree", "--in", top=max(len(D), 1)):
        total[r["vertex"]] += r["in_degree"]
    return max(total, key=total.get)


def average(d):
    return sum(d.values()) / len(d)


A = {
    "pagerank": lambda: D.pagerank(**T),
    "hits": lambda: D.hits(**T),
    "eigenvector_centrality": lambda: D.eigenvector(**T),
    "katz_centrality": lambda: D.katz(**T),
    "out_degree_centrality": lambda: {v: d / (len(D) - 1) for v, d in D.degree().items()},
    "betweenness_centrality, k=10": lambda: D.betweenness(samples=10, **T),
    "betweenness_centrality, k=100": lambda: D.betweenness(samples=100, **T),
    "is_weakly_connected": lambda: D.components(**T)["components"] == 1,
    "number_weakly_connected_components": lambda: D.components(**T)["components"],
    "weakly_connected_components": lambda: D.component_sets(**T),
    "overall_reciprocity": lambda: D.reciprocity(**T),
    "single_source_shortest_path_length": lambda: D.distances(H, **T),
    "descendants": lambda: D.distances(H, **T).keys() - {H},
    "triangles": lambda: U.vertex_triangles(**T),
    "clustering": lambda: U.clustering(**T),
    "average_clustering": lambda: average(U.clustering(**T)),
    "transitivity": lambda: U.transitivity(**T),
    "core_number": lambda: U.core_numbers(**T),
    "louvain_communities": lambda: U.communities(**T),
}
H = hub() if not only or {"descendants", "single_source_shortest_path_length"} & set(only) else None
for name in only or A:
    times = []
    for i in range(4):
        t = time.perf_counter()
        r = A[name]()
        times.append(time.perf_counter() - t)
        if i == 0:
            value = r if isinstance(r, (int, float, bool)) else f"{type(r).__name__}:{len(r)}"
        del r
    print(json.dumps({"algo": name, "seconds": sorted(times[1:])[1], "runs": [round(x, 5) for x in times], "value": value}), flush=True)
