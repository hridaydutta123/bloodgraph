"""How close are the PageRank scores of nx-cugraph and BloodGraph to the true ones?

usage: nx_cugraph_accuracy.py ref|gpu|ours DIRECTED.bgraph WORKDIR
Run `ref` first (SciPy, iterated until nothing changes), then the other two.
`gpu` also times nx-cugraph with a tolerance that gives BloodGraph's accuracy.
"""
import json, sys, time
import numpy as np

mode, path, work = sys.argv[1:]
raw = np.memmap(path, dtype=np.uint8, mode="r")
n, m = (int(x) for x in np.frombuffer(raw[8:24], dtype="<u8"))
off = np.frombuffer(raw[32:32 + 8 * (n + 1)], dtype="<u8").astype(np.int64)
dst = np.frombuffer(raw[32 + 8 * (n + 1):32 + 8 * (n + 1) + 4 * m], dtype="<u4").astype(np.int32)

if mode == "ref":
    import scipy.sparse as sp
    out = np.diff(off).astype(float)
    P = sp.csr_array((np.ones(m), dst, off), shape=(n, n)).T.tocsr()
    x, inv, sink = np.full(n, 1 / n), np.divide(1, out, where=out > 0, out=np.zeros(n)), out == 0
    for i in range(400):
        y = 0.85 * (P @ (x * inv)) + (0.15 + 0.85 * x[sink].sum()) / n
        y /= y.sum()
        step, x = np.abs(y - x).sum(), y
        if step < 1e-14:
            break
    np.save(f"{work}/ref.npy", x)
    print(json.dumps({"sweeps": i + 1, "last_step": step}))
    sys.exit()

ref = np.load(f"{work}/ref.npy")


def report(label, call):
    times = []
    for _ in range(4):
        t = time.perf_counter()
        r = call()
        times.append(time.perf_counter() - t)
    x = np.fromiter((r[k] for k in range(n)) if mode == "gpu" else r.values(), float, n)
    top = lambda v: set(np.argpartition(-v, 100)[:100].tolist())
    print(json.dumps({"who": label, "seconds": sorted(times[1:])[1], "l1_error": float(np.abs(x - ref).sum()),
                      "top100_right": len(top(x) & top(ref))}), flush=True)


if mode == "ours":
    import bloodgraph as bg
    g = bg.read(path)
    report("bloodgraph", lambda: g.pagerank(threads=28))
else:
    import rmm
    rmm.reinitialize(pool_allocator=True, initial_pool_size=6 * 2**30)
    import cupy as cp, networkx as nx, nx_cugraph as nxcg
    G = nxcg.DiGraph.from_coo(n, cp.asarray(np.repeat(np.arange(n, dtype=np.int32), np.diff(off))), cp.asarray(dst))
    report("nx-cugraph, default", lambda: nx.pagerank(G, backend="cugraph"))
    for step in (1e-6, 1e-8):
        report(f"nx-cugraph, total step < {step:g}", lambda: nx.pagerank(G, tol=step / n, max_iter=1000, backend="cugraph"))
