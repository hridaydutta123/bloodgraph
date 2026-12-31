#!/usr/bin/env python3
"""Case: a software supply chain.

Debian 12 "bookworm": every package in the archive and what it needs to run. The questions a
maintainer or a security team asks are "if this package breaks, how much of the archive breaks
with it" and "which packages hold everything together".

An arc a -> b means "if a breaks, b breaks", because b needs a.
"""
import os, random, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as c

BREAKS = c.DATA / "debian" / "breaks.csv"
NCOL = c.WORK / "debian.ncol"          # the same arcs, space separated, for igraph
G = c.WORK / "debian.bgraph"
UND = c.WORK / "debian-und.bgraph"
DEPS = c.WORK / "debian-depends.bgraph"
SAMPLE = 200


def main():
    c.start("supply-chain")
    import networkx as nx
    import igraph

    with open(NCOL, "w") as f:
        for line in open(BREAKS):
            f.write(line.replace(",", " "))

    # ---- load the file
    c.time_it("load", "bloodgraph", lambda: c.bg("import", BREAKS, "-o", G, "--directed"))
    _, Gnx = c.time_it("load", "networkx",
                       lambda: nx.read_edgelist(BREAKS, delimiter=",", create_using=nx.DiGraph), reps=1)
    _, Gig = c.time_it("load", "igraph", lambda: igraph.Graph.Read_Ncol(str(NCOL), directed=True), reps=1,
                       note="from a space-separated copy, the format igraph reads fastest")

    info = {r["metric"]: r["value"] for r in c.bg_json("info", G)}
    c.fact("packages", int(info["vertices"]))
    c.fact("arcs", int(info["arcs"]))

    # ---- question 1: if this package breaks, how many break with it?
    _, out = c.time_it("blast-radius-all", "bloodgraph",
                       lambda: c.bg("reachability", G, "--format", "csv"), reps=3,
                       note="every package in the archive, in one command")
    counts = {}
    for line in out.strip().split("\n")[1:]:
        v, n = line.rsplit(",", 1)
        counts[v] = int(n)
    top = sorted(counts.items(), key=lambda kv: -kv[1])[:12]
    c.answer("blast-radius-all", ["Package", "Packages that break with it"], [[k, v] for k, v in top])

    # NetworkX and igraph answer one package at a time, so the whole archive is a loop.
    names = sorted(counts)
    c.time_it("blast-radius-all", "networkx",
              lambda: [len(nx.descendants(Gnx, v)) for v in names], reps=1,
              note="one search per package")
    c.time_it("blast-radius-all", "igraph",
              lambda: [len(x) - 1 for x in Gig.neighborhood(order=Gig.vcount(), mode="out")], reps=1,
              note="one search per package")

    pick = random.Random(7).sample(names, SAMPLE)
    same = all(len(nx.descendants(Gnx, v)) == counts[v] for v in pick)
    c.check(f"breakage counts of {SAMPLE} packages match NetworkX", same)

    # ---- question 2: single points of failure
    c.bg("import", BREAKS, "-o", UND, "--simple")  # 69 pairs need each other; keep one link
    _, out = c.time_it("articulation", "bloodgraph", lambda: c.bg("articulation", UND, "--format", "csv"))
    cut = {l.split(",")[0] for l in out.strip().split("\n")[1:] if l}
    c.fact("articulation_points", len(cut))
    Gu = nx.Graph(Gnx)
    _, mine = c.time_it("articulation", "networkx", lambda: set(nx.articulation_points(Gu)), reps=1)
    c.time_it("articulation", "igraph", lambda: Gig.as_undirected().articulation_points(), reps=3)
    c.check("the same cut packages as NetworkX", mine == cut, f"{len(cut):,} packages")

    # ---- question 3: what does one package pull in?
    c.bg("import", c.DATA / "debian" / "depends.csv", "-o", DEPS, "--directed")
    shown = []
    for pkg in ("ffmpeg", "python3", "nginx"):
        rows = c.bg_json("bfs", DEPS, "--from", pkg)
        hops = max(int(r["distance"]) for r in rows)
        shown.append([pkg, len(rows) - 1, hops])
    c.answer("one-package", ["Package", "Packages it pulls in", "Longest chain, in steps"], shown)

    # ---- question 4: the core of the archive
    _, out = c.time_it("kcore", "bloodgraph", lambda: c.bg("kcore", UND, "--format", "csv"))
    c.time_it("kcore", "networkx", lambda: nx.core_number(Gu), reps=1)
    c.time_it("kcore", "igraph", lambda: Gig.as_undirected().coreness(), reps=3)
    k = {}
    for line in out.strip().split("\n")[1:]:
        v, n = line.rsplit(",", 1)
        k[v] = int(n)
    c.check("the same k-core numbers as NetworkX", nx.core_number(Gu) == k, f"deepest core {max(k.values())}")
    c.fact("max_core", max(k.values()))


if __name__ == "__main__":
    main()
