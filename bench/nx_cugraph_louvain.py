"""Modularity of the communities both sides find, scored by the same code.

usage: nx_cugraph_louvain.py ours|gpu UNDIRECTED.bgraph
"""
import sys
import numpy as np

mode, path = sys.argv[1:]
raw = np.memmap(path, dtype=np.uint8, mode="r")
n, m = (int(x) for x in np.frombuffer(raw[8:24], dtype="<u8"))
off = np.frombuffer(raw[32:32 + 8 * (n + 1)], dtype="<u8").astype(np.int64)
dst = np.frombuffer(raw[32 + 8 * (n + 1):32 + 8 * (n + 1) + 4 * m], dtype="<u4").astype(np.int32)
src = np.repeat(np.arange(n, dtype=np.int32), np.diff(off))
if mode == "ours":
    import bloodgraph as bg
    g = bg.read(path)
    label = np.array(g._columns("communities", membership=True, threads=28)[1], dtype=np.int64)
else:
    import rmm
    rmm.reinitialize(pool_allocator=True, initial_pool_size=6 * 2**30)
    import cupy as cp, networkx as nx, nx_cugraph as nxcg
    G = nxcg.Graph.from_coo(n, cp.asarray(src), cp.asarray(dst))
    label = np.empty(n, dtype=np.int64)
    for i, c in enumerate(nx.community.louvain_communities(G, backend="cugraph")):
        label[np.fromiter(c, np.int64, len(c))] = i
size = np.bincount(label, weights=np.diff(off))
print(mode, "modularity", round(float((label[src] == label[dst]).sum() / m - ((size / m) ** 2).sum()), 4))
