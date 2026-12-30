"""Only the calculation, on the same files as nx_cugraph_worker.py and nx_cugraph_ours.py.

usage: gpu_calc.py cugraph|bloodgraph DIRECTED.bgraph UNDIRECTED.bgraph [algo ...]

cuGraph is called directly, with the graph on the GPU, and its result stays there.
BloodGraph reports its own calculation time (--profile), with the graph loaded. One
warm-up, then the median of three. PageRank, HITS and eigenvector must solve their
equation to LIMIT; cuGraph runs in single and double precision with several
tolerances, and its fastest run within the limit counts. Betweenness starts from the
same vertices on both sides. "answer" is one number that both sides should agree on
(for Louvain, the modularity reached: higher is better). Prints one JSON line per run.
"""
import json, os, re, sys, time
import numpy as np
from graph_error import Reference, load_bgraph

LIMIT = 1e-6
side, directed, undirected, *only = sys.argv[1:]
SOLVED = ["pagerank", "hits", "eigenvector_centrality"]
ON_DIRECTED = SOLVED + ["betweenness_centrality, k=10", "betweenness_centrality, k=100",
                        "single_source_shortest_path_length"]
ALGOS = ON_DIRECTED + ["weakly_connected_components", "triangles", "core_number", "k_truss, k=5", "louvain_communities"]


def answer(algo, x):
    """One number to compare. x: scores, distances, counts or labels by vertex."""
    if algo.startswith("betweenness"):
        return float((x ** 2).sum() / x.sum() ** 2)  # the same whatever the scale
    if algo == "louvain_communities":
        n, off, dst = load_bgraph(undirected)
        src = np.repeat(np.arange(n), np.diff(off))
        total = np.bincount(x, weights=np.diff(off)) / len(dst)
        return float((x[src] == x[dst]).mean() - (total ** 2).sum())
    if algo == "weakly_connected_components":
        return len(np.unique(x))
    if algo == "single_source_shortest_path_length":
        return [len(x), int(x.sum())]  # vertices reached, and all their distances
    return int(x.sum()) // (3 if algo == "triangles" else 1)


def median(call, look):
    times = []
    for i in range(4):
        t = time.perf_counter()
        r = call()
        times.append(time.perf_counter() - t)
        if i == 0:
            good = look(r)
        del r
        if i and (not good or sum(times) > 20):
            break
    return sorted(times[1:])[(len(times) - 1) // 2]


def show(algo, seconds, **more):
    print(json.dumps({"algo": algo, "who": side, "seconds": seconds, **more}), flush=True)


def ours():
    import tempfile
    import bloodgraph as bg
    folder = tempfile.TemporaryDirectory()
    scratch = folder.name
    d, u = bg.read(directed), bg.read(undirected)
    n, off, dst = load_bgraph(directed)
    hub = d._name(int(np.argmax(np.diff(off) + np.bincount(dst, minlength=n))))  # as in nx_cugraph_worker.py
    ref = Reference(n, off, dst) if not only or set(SOLVED) & set(only) else None
    calls = {"pagerank": "pagerank", "hits": "hits", "eigenvector_centrality": "eigenvector",
             "betweenness_centrality, k=10": "betweenness --samples 10", "betweenness_centrality, k=100": "betweenness --samples 100",
             "weakly_connected_components": "components --membership", "triangles": "triangles --per-vertex",
             "core_number": "kcore", "k_truss, k=5": f"ktruss --k 5 -o {scratch}/truss.bgraph", "louvain_communities": "communities --membership"}
    for algo in only or ALGOS:
        g = d if algo in ON_DIRECTED else u
        command, *rest = calls.get(algo, "bfs").split() + ([] if algo in calls else ["--from", str(d._all_names()[hub] if d._has_names else hub)])
        g.degree()  # start the engine
        spent = []
        for i in range(4):
            code, output, message = g._engine.ask([command, g.path, *rest, "--threads", os.cpu_count(), "--profile", "--format", "raw"])
            assert code == 0, message
            spent.append(int(re.search(rb"compute_us=(\d+)", message)[1]) / 1e6)
        if algo.startswith("k_truss"):  # it writes the network it found; count the edges
            show(algo, sorted(spent[1:])[1], answer=int(re.search(rb" m=(\d+)", message)[1]))
            continue
        rows, some = (int(x) for x in np.frombuffer(output[0], "<u8", 2))
        at = 24 + (8 * rows if some else 0)  # past the header, vertex numbers and type of the column
        x = np.frombuffer(output[0], "<f8" if algo in SOLVED or algo.startswith("bet") else "<i8", rows, at)
        more = {"error": ref.error(algo, x)} if algo in SOLVED else {"answer": answer(algo, x)}
        show(algo, sorted(spent[1:])[1], **more)


def gpu():
    import rmm
    rmm.reinitialize(pool_allocator=True, initial_pool_size=int(float(os.environ.get("CUGRAPH_POOL_GB", 6)) * 2**30))
    import cudf, cugraph
    n, off, dst = load_bgraph(directed)
    hub = int(np.argmax(np.diff(off) + np.bincount(dst, minlength=n)))
    ref = Reference(n, off, dst)

    def build(path, is_directed, precision=None):
        n, off, dst = load_bgraph(path)
        src = np.repeat(np.arange(n, dtype=np.int32), np.diff(off))
        if not is_directed:
            src, dst = src[src < dst], dst[src < dst]
        frame = cudf.DataFrame({"s": src, "d": dst})
        if precision:
            frame["w"] = np.ones(len(src), dtype=precision)
        g = cugraph.Graph(directed=is_directed)
        g.from_cudf_edgelist(frame, source="s", destination="d", renumber=True, **({"weight": "w"} if precision else {}))
        return g

    def dense(frame, name):
        frame = frame.to_pandas()
        x = np.zeros(n, dtype=frame[name].dtype)
        x[frame["vertex"].to_numpy()] = frame[name].to_numpy()
        return x

    columns = {"pagerank": "pagerank", "hits": "hubs", "eigenvector_centrality": "eigenvector_centrality"}
    solve = {"pagerank": lambda g, tol: cugraph.pagerank(g, tol=tol, max_iter=1000),
             "hits": lambda g, tol: cugraph.hits(g, tol=tol, max_iter=10000),
             "eigenvector_centrality": lambda g, tol: cugraph.eigenvector_centrality(g, tol=tol, max_iter=10000)}
    # The vertices BloodGraph starts from. One without edges is not in cuGraph's graph and adds nothing.
    starts = {k: [v for v in range(0, k * (n // k), n // k) if ref.linked[v]] for k in (10, 100)}
    plain = {"betweenness_centrality, k=10": lambda g: cugraph.betweenness_centrality(g, k=starts[10], normalized=False),
             "betweenness_centrality, k=100": lambda g: cugraph.betweenness_centrality(g, k=starts[100], normalized=False),
             "weakly_connected_components": cugraph.weakly_connected_components,
             "single_source_shortest_path_length": lambda g: cugraph.bfs(g, hub),
             "triangles": cugraph.triangle_count, "core_number": cugraph.core_number,
             "k_truss, k=5": lambda g: cugraph.k_truss(g, 5), "louvain_communities": cugraph.louvain}

    def result(algo, r):
        if algo == "single_source_shortest_path_length":
            x = r["distance"].to_pandas().to_numpy()
            return answer(algo, x[(x >= 0) & (x < n)].astype(np.int64))
        size = load_bgraph(undirected)[0]
        if algo == "louvain_communities":
            frame, x = r[0].to_pandas(), np.arange(size) + size  # a vertex without edges is on its own
            x[frame["vertex"].to_numpy()] = frame["partition"].to_numpy()
            return answer(algo, x)
        if algo.startswith("k_truss"):
            return r.number_of_edges()
        if algo == "weakly_connected_components":
            return answer(algo, r["labels"].to_pandas().to_numpy()) + size - len(r)
        if algo.startswith("betweenness"):
            x, k = dense(r, "betweenness_centrality"), starts[int(algo.split("=")[1])]
            x[k] *= (len(k) - 1) / len(k)  # cuGraph scales the starting vertices up by this much
            return answer(algo, x)
        return answer(algo, r["counts" if algo == "triangles" else "core_number"].to_pandas().to_numpy())
    held = (None, None)
    for algo in only or ALGOS:
        for precision in (["float32", "float64"] if algo in SOLVED else [None]):
            if held[0] != (algo in ON_DIRECTED, precision):
                held = (None, None)  # free one graph before the next
                held = ((algo in ON_DIRECTED, precision), build(directed if algo in ON_DIRECTED else undirected, algo in ON_DIRECTED, precision))
            g = held[1]
            for tol in ([10.0 ** -d for d in range(5, 15)] if algo in SOLVED else [None]):
                more = {}

                def keep(r):
                    if tol:
                        more["error"] = ref.error(algo, dense(r, columns[algo]), linked=True)
                    else:
                        more["answer"] = result(algo, r)
                    return more.get("error", 0) <= LIMIT  # a run that misses it is timed once
                try:
                    seconds = median((lambda: solve[algo](g, tol)) if tol else (lambda: plain[algo](g)), keep)
                except Exception as e:
                    show(algo, None, precision=precision, tol=tol, failed=f"{type(e).__name__}: {str(e)[:120]}")
                    continue
                show(algo, seconds, precision=precision, tol=tol, **more)
                if tol and more["error"] <= LIMIT:
                    break  # smaller tolerances only take longer


ours() if side == "bloodgraph" else gpu()
