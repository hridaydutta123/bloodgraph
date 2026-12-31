#!/usr/bin/env python3
"""Case: the streets of a city.

Berlin from OpenStreetMap: every junction a car can drive through and every stretch of road
between two junctions, weighted by the minutes it takes to drive it at the posted speed.

The questions a traffic planner or a delivery firm asks: how long is the drive between these
places, which streets carry the traffic that only passes through, and which junctions would cut
the city in two if they closed.
"""
import os, random, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as c

ROADS = c.DATA / "osm" / "berlin.csv"
NAMES = c.DATA / "osm" / "streets.csv"
G = c.WORK / "berlin.bgraph"
UND = c.WORK / "berlin-und.bgraph"
NCOL = c.WORK / "berlin.ncol"
TRIPS = 1000
SAMPLES = 100


def main():
    c.start("city-streets")
    import networkx as nx
    import igraph

    with open(NCOL, "w") as f:
        for line in open(ROADS):
            f.write(line.replace(",", " "))

    c.time_it("load", "bloodgraph", lambda: c.bg("import", ROADS, "-o", G, "--directed", "--weights"))

    def load_nx():
        G2 = nx.DiGraph()
        for line in open(ROADS):
            a, b, w = line.split(",")
            G2.add_edge(int(a), int(b), weight=float(w))
        return G2
    _, Gnx = c.time_it("load", "networkx", load_nx, reps=1)
    _, Gig = c.time_it("load", "igraph", lambda: igraph.Graph.Read_Ncol(str(NCOL), directed=True, weights=True),
                       reps=1, note="from a space-separated copy")

    info = {r["metric"]: r["value"] for r in c.bg_json("info", G)}
    c.fact("junctions", int(info["vertices"]))
    c.fact("roads", int(info["arcs"]))
    street = {}
    for line in open(NAMES, encoding="utf-8"):
        a, b, name = line.rstrip("\n").split(",", 2)
        street[(int(a), int(b))] = name

    # ---- how long is the drive from here to everywhere? the shape of a delivery round
    starts = random.Random(5).sample(sorted(Gnx), 20)
    _, mine = c.time_it("distances-from-one", "bloodgraph",
                        lambda: [c.bg(*("dijkstra", G, "--from", s, "--format", "csv")) for s in starts],
                        reps=2, note=f"{len(starts)} starting points, every junction reached")
    _, theirs = c.time_it("distances-from-one", "networkx",
                          lambda: [nx.single_source_dijkstra_path_length(Gnx, s, weight="weight") for s in starts],
                          reps=1, note=f"{len(starts)} starting points")
    c.time_it("distances-from-one", "igraph",
              lambda: [Gig.distances(source=Gig.vs.find(name=str(s)).index, weights="weight", mode="out")
                       for s in starts], reps=1, note=f"{len(starts)} starting points")

    got = {}
    for line in mine[0].strip().split("\n")[1:]:
        v, d = line.rsplit(",", 1)
        if d not in ("inf", ""):
            got[int(v)] = float(d)
    want = theirs[0]
    same = all(abs(got[v] - want[v]) < 1e-6 for v in want if v in got) and len(got) == len(want)
    c.check("the same driving times as NetworkX", same, f"{len(got):,} junctions from one start")

    # ---- which streets carry the through traffic?
    _, out = c.time_it("through-traffic", "bloodgraph",
                       lambda: c.bg("edge-betweenness", G, "--samples", SAMPLES, "--top", 400, "--format", "csv"),
                       reps=2, note=f"estimated from {SAMPLES} junctions")
    c.time_it("through-traffic", "networkx",
              lambda: nx.edge_betweenness_centrality(Gnx, k=SAMPLES, seed=1), reps=1,
              note=f"the same {SAMPLES} junctions' worth of work")
    c.write(kind="time", task="through-traffic", tool="igraph", seconds=None, status="n/a",
            note="igraph has no sampling: it would have to start from all 251,322 junctions")

    seen, rows, best = set(), [], None
    for line in out.strip().split("\n")[1:]:
        parts = line.split(",")
        if len(parts) < 3:
            continue
        a, b, score = int(parts[0]), int(parts[1]), float(parts[2])
        best = best or score
        name = street.get((a, b)) or street.get((b, a))
        if name and name not in seen:
            seen.add(name)
            rows.append([name, round(100 * score / best)])
        if len(rows) == 12:
            break
    c.answer("through-traffic", ["Street", "Through traffic, busiest = 100"], rows,
             note=f"estimated from {SAMPLES} starting junctions")

    # ---- which junctions hold the city together?
    c.bg("import", ROADS, "-o", UND, "--simple", "--unweighted")
    _, out = c.time_it("cut-junctions", "bloodgraph", lambda: c.bg("articulation", UND, "--format", "csv"), reps=3)
    cut = {int(l.split(",")[0]) for l in out.strip().split("\n")[1:] if l}
    c.fact("cut_junctions", len(cut))
    Gu = nx.Graph(Gnx)
    _, mine = c.time_it("cut-junctions", "networkx", lambda: set(nx.articulation_points(Gu)), reps=1)
    c.time_it("cut-junctions", "igraph", lambda: Gig.as_undirected().articulation_points(), reps=3)
    c.check("the same junctions as NetworkX", mine == cut, f"{len(cut):,} junctions")

    # ---- how far apart is the city?
    c.answer("city", ["Measure", "Value"], [
        ["Junctions", f"{int(info['vertices']):,}"],
        ["Stretches of road", f"{int(info['arcs']):,}"],
        ["Junctions that would cut the map if closed", f"{len(cut):,}"],
    ])


if __name__ == "__main__":
    main()
