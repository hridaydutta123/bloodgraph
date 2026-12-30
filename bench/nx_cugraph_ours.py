"""BloodGraph's side of NVIDIA's nx-cugraph benchmark, one JSON line per algorithm.

usage: nx_cugraph_ours.py DIRECTED.bgraph UNDIRECTED.bgraph THREADS [algo ...]

Timed like nx_cugraph_worker.py: one warm-up, then the median of three calls,
each from the Python call until its Python result exists. The engine has the graph
in memory already, as the GPU does.
"""
import json, sys, time
import bloodgraph as bg

directed, undirected, threads, *only = sys.argv[1:]
T = dict(threads=int(threads))
D, U = bg.read(directed), bg.read(undirected)


def hub():
    """The vertex with most in- plus out-arcs, as NVIDIA picks it."""
    out, into = D.degree(), D.in_degree()
    return max(out, key=lambda v: out[v] + into[v])


def swapped():
    """NVIDIA's personalization: each vertex gets the PageRank of one from the other half of the list."""
    v, x = zip(*D.pagerank(**T).items())
    half = len(v) // 2
    return dict(zip(v, x[half:2 * half] + x[:half] + x[2 * half:]))


A = {
    "pagerank": lambda: D.pagerank(**T),
    "pagerank_personalized": lambda: D.pagerank(personalization=P, **T),
    "hits": lambda: D.hits(**T),
    "eigenvector_centrality": lambda: D.eigenvector(**T),
    "katz_centrality": lambda: D.katz(**T),
    "out_degree_centrality": lambda: D.degree_centrality(),
    "betweenness_centrality, k=10": lambda: D.betweenness(samples=10, **T),
    "betweenness_centrality, k=100": lambda: D.betweenness(samples=100, **T),
    "is_weakly_connected": lambda: D.components(**T)["components"] == 1,
    "number_weakly_connected_components": lambda: D.components(**T)["components"],
    "weakly_connected_components": lambda: D.component_sets(**T),
    "overall_reciprocity": lambda: D.reciprocity(**T),
    "single_source_shortest_path_length": lambda: D.distances(H, **T),
    "descendants": lambda: D.reachable(H, **T),
    "triangles": lambda: U.vertex_triangles(**T),
    "clustering": lambda: U.clustering(**T),
    "average_clustering": lambda: U.average_clustering(**T),
    "transitivity": lambda: U.transitivity(**T),
    "core_number": lambda: U.core_numbers(**T),
    "k_truss": lambda: U.k_truss(2, **T),
    "louvain_communities": lambda: U.communities(**T),
}
P = swapped() if not only or "pagerank_personalized" in only else None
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
