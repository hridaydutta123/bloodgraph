#!/usr/bin/env python3
"""Head-to-head: BloodGraph CLI vs NetworkX vs python-igraph on identical fixtures.

Method: same BA fixture (exported through the .bgraph format), cold start per
command, wall clock via subprocess + time.perf_counter, peak RSS via
resource.getrusage of children. Records results to bench/RESULTS.md.
"""
import json
import os
import resource
import subprocess
import sys
import tempfile
import time

import igraph as ig
import networkx as nx

BG = os.environ.get("BG", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "bloodgraph"))


def wall(fn, reps=3):
    best = float("inf")
    for _ in range(reps):
        t0 = time.perf_counter()
        fn()
        best = min(best, max(0.0, time.perf_counter() - t0))
    return best


def bg(args):
    subprocess.run([BG] + args, check=True, capture_output=True)


def kid_rss_kb():
    return resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss


def main():
    n, m = 20000, 10
    tmp = tempfile.mkdtemp(prefix="bgcmp-")
    bgraph = os.path.join(tmp, "net.bgraph")
    edge_csv = os.path.join(tmp, "net.csv")

    subprocess.run([BG, "generate", "--model", "barabasi-albert",
                    "--nodes", str(n), "--m", str(m), "--seed", "42",
                    "-o", bgraph], check=True, capture_output=True)

    raw = open(bgraph, "rb").read()
    nv = int.from_bytes(raw[8:16], "little")
    narcs = int.from_bytes(raw[16:24], "little")
    off = [int.from_bytes(raw[32 + 8 * i: 40 + 8 * i], "little") for i in range(nv + 1)]
    tb = 32 + 8 * (nv + 1)
    edges = []
    for v in range(nv):
        for i in range(off[v], off[v + 1]):
            w = int.from_bytes(raw[tb + 4 * i: tb + 4 * i + 4], "little")
            if v < w:
                edges.append((v, w))
    with open(edge_csv, "w") as f:
        for a, b in edges:
            f.write(f"{a},{b}\n")
    ncol = os.path.join(tmp, "net.ncol")
    with open(ncol, "w") as f:
        for a, b in edges:
            f.write(f"{a} {b}\n")

    rows = []

    # BloodGraph: fresh process per command (cold start included)
    def t_bg_pagerank():
        bg(["pagerank", bgraph, "--format", "json", "--top", "1"])
    def t_bg_triangles():
        bg(["triangles", bgraph])
    def t_bg_kcore():
        bg(["kcore", bgraph, "--format", "json", "--top", "1"])
    def t_bg_components():
        bg(["components", bgraph, "--format", "json"])
    def t_bg_import():
        bg(["import", edge_csv, "-o", os.path.join(tmp, "x.bgraph")])

    r0 = kid_rss_kb()
    rows.append(("BloodGraph", "pagerank", wall(t_bg_pagerank)))
    rows.append(("BloodGraph", "triangles", wall(t_bg_triangles)))
    rows.append(("BloodGraph", "kcore", wall(t_bg_kcore)))
    rows.append(("BloodGraph", "components", wall(t_bg_components)))
    rows.append(("BloodGraph", "import(csv)", wall(t_bg_import)))
    bg_rss = kid_rss_kb() - r0

    # NetworkX
    G = nx.Graph()
    G.add_edges_from(edges)

    def nx_load():
        return nx.Graph(edges)
    rows.append(("NetworkX", "import(csv)", wall(nx_load)))

    def nx_pagerank():
        nx.pagerank(G, alpha=0.85, tol=1e-8)
    rows.append(("NetworkX", "pagerank", wall(nx_pagerank)))
    rows.append(("NetworkX", "triangles", wall(lambda: nx.triangles(G))))
    rows.append(("NetworkX", "kcore", wall(lambda: nx.core_number(G))))
    rows.append(("NetworkX", "components", wall(lambda: list(nx.connected_components(G)))))

    # igraph
    gi = ig.Graph(n=nv, edges=edges)

    def ig_load():
        ig.Graph.Read_Ncol(ncol, names=False, directed=False)
    rows.append(("igraph", "import(csv)", wall(ig_load)))
    rows.append(("igraph", "pagerank", wall(lambda: gi.pagerank(damping=0.85))))
    rows.append(("igraph", "triangles", wall(lambda: ig.Graph.list_triangles(gi))))
    rows.append(("igraph", "kcore", wall(lambda: gi.shell_index())))
    rows.append(("igraph", "components", wall(lambda: gi.connected_components())))

    print(f"fixture: BA n={nv} m={narcs} arcs (undirected)\n")
    print(f"{'workload':<14}{'BloodGraph':>14}{'NetworkX':>14}{'igraph':>14}   (seconds, lower better)")
    for wl in ["import(csv)", "pagerank", "triangles", "kcore", "components"]:
        vals = {}
        for lib, workload, secs in rows:
            if workload == wl:
                vals[lib] = secs
        print(f"{wl:<14}{vals.get('BloodGraph', float('nan')):>14.4f}"
              f"{vals.get('NetworkX', float('nan')):>14.4f}"
              f"{vals.get('igraph', float('nan')):>14.4f}")
    print(f"\nBloodGraph peak child RSS across runs: ~{bg_rss // 1024} MiB")


if __name__ == "__main__":
    main()
