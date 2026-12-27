#!/usr/bin/env python3
"""Layout benchmark: BloodGraph FR (in-engine) vs NetworkX spring_layout vs igraph FR.
Same BA fixtures; BloodGraph includes process launch + graph load + layout."""
import os
import subprocess
import sys
import tempfile
import time

import igraph as ig
import networkx as nx

HERE = os.path.dirname(os.path.abspath(__file__))
BG = os.environ.get("BG", os.path.join(HERE, "..", "bloodgraph"))



def main():
    tmp = tempfile.mkdtemp(prefix="bglayout-")
    print("| nodes | arcs | BloodGraph (load+FR+svg) | NetworkX spring | igraph FR |")
    print("|---|---|---|---|---|")
    rows = []
    for n in [500, 2000, 5000]:
        bgraph = os.path.join(tmp, f"g{n}.bgraph")
        subprocess.run([BG, "generate", "--model", "barabasi-albert",
                        "--nodes", str(n), "--m", "10", "--seed", "7",
                        "-o", bgraph], check=True, capture_output=True)
        raw = open(bgraph, "rb").read()
        nv = int.from_bytes(raw[8:16], "little")
        off = [int.from_bytes(raw[32+8*i:40+8*i], "little") for i in range(nv+1)]
        tb = 32 + 8*(nv+1)
        edges = [(v, int.from_bytes(raw[tb+4*i:tb+4*i+4], "little"))
                 for v in range(nv) for i in range(off[v], off[v+1])]
        edges = [(a, b) for a, b in edges if a < b]
        G = nx.Graph(); G.add_edges_from(edges)
        gi = ig.Graph(n=nv, edges=edges)
        out_svg = os.path.join(tmp, f"out{n}.svg")
        best = {}
        for rep in range(3):
            t0 = time.perf_counter()
            subprocess.run([BG, "visualize", bgraph, "--svg", "-o", out_svg],
                           check=True, capture_output=True)
            best.setdefault("bg", []).append(time.perf_counter() - t0)
            t0 = time.perf_counter()
            nx.spring_layout(G, iterations=60, seed=7)
            best.setdefault("nx", []).append(time.perf_counter() - t0)
            t0 = time.perf_counter()
            gi.layout_fruchterman_reingold(niter=60, grid=False)
            best.setdefault("ig", []).append(time.perf_counter() - t0)
        bgv = min(best["bg"]); nxv = min(best["nx"]); igv = min(best["ig"])
        rows.append((nv, len(edges), bgv, nxv, igv))
        print(f"| {nv} | {len(edges)} | {bgv:.4f} s | {nxv:.4f} s | {igv:.4f} s |")
    with open(os.path.join(HERE, "LAYOUT_RESULTS.md"), "a") as f:
        f.write("## Layout benchmark (best of 3, " + time.strftime("%Y-%m-%d") + ")\n\n")
        f.write("| nodes | arcs | BloodGraph (load+FR+svg) | NetworkX spring | igraph FR |\n|---|---|---|---|---|\n")
        for nv, m, bgv, nxv, igv in rows:
            f.write(f"| {nv} | {m} | {bgv:.4f} s | {nxv:.4f} s | {igv:.4f} s |\n")
        f.write("\nBloodGraph timing includes process launch, .bgraph load, 60-iteration\n")
        f.write("Fruchterman-Reingold in pure Blood, and SVG emission.\n\n")

if __name__ == "__main__":
    main()
