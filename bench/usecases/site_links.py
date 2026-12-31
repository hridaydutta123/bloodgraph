#!/usr/bin/env python3
"""Case: the internal links of a large website.

Simple English Wikipedia: 286,948 articles and 13.3 million links between them, redirects
followed. Any site with a lot of pages has the same questions. Which pages does the site's own
linking push to the top? Which pages can a reader never arrive at? Where does a link from the
front page go furthest? How far is each page from the entrance?
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as c

LINKS = c.DATA / "wiki" / "links.csv"
TITLES = c.DATA / "wiki" / "titles.csv"
G = c.WORK / "wiki.bgraph"
NCOL = c.WORK / "wiki.ncol"
HOME = "Main_Page"


def main():
    c.start("site-links")
    import bloodgraph as bg
    import networkx as nx
    import igraph

    with open(NCOL, "w") as f:
        for line in open(LINKS):
            f.write(line.replace(",", " "))
    title = {}
    for line in open(TITLES, encoding="utf-8"):
        pid, name = line.rstrip("\n").split(",", 1)
        title[int(pid)] = name.replace("_", " ")

    c.time_it("load", "bloodgraph", lambda: c.bg("import", LINKS, "-o", G, "--directed", "--simple", "--compact"))
    _, Gig = c.time_it("load", "igraph", lambda: igraph.Graph.Read_Ncol(str(NCOL), directed=True), reps=1,
                       note="from a space-separated copy")
    _, Gnx = c.time_it("load", "networkx",
                       lambda: nx.read_edgelist(LINKS, delimiter=",", nodetype=int, create_using=nx.DiGraph),
                       reps=1)
    g = bg.read(G, directed=True)
    info = {r["metric"]: r["value"] for r in c.bg_json("info", G)}
    c.fact("pages", int(info["vertices"]))
    c.fact("links", int(info["arcs"]))

    # ---- which pages does the site's own linking push to the top?
    _, out = c.time_it("pagerank", "bloodgraph", lambda: c.bg("pagerank", G, "--format", "csv"), reps=3)
    _, ig_rank = c.time_it("pagerank", "igraph", lambda: Gig.pagerank(), reps=3)
    _, nx_rank = c.time_it("pagerank", "networkx", lambda: nx.pagerank(Gnx), reps=1)
    rank = {}
    for line in out.strip().split("\n")[1:]:
        v, s = line.rsplit(",", 1)
        rank[int(v)] = float(s)
    top = sorted(rank.items(), key=lambda kv: -kv[1])[:12]
    c.answer("pagerank", ["Page", "Share of a reader's attention"],
             [[title.get(v, v), f"{s:.4%}"] for v, s in top])

    # NetworkX stops early by default; compare with it run to convergence.
    tight = nx.pagerank(Gnx, tol=1e-13, max_iter=10000)
    worst = max(abs(rank[v] - tight[v]) for v in tight)
    loose = max(abs(nx_rank[v] - tight[v]) for v in tight)
    c.check("the same ranking as NetworkX run to convergence", worst < 1e-8, f"largest difference {worst:.1g}")
    c.fact("bloodgraph_gap", worst)
    c.fact("networkx_default_gap", loose)
    ig_at = {int(v["name"]): v.index for v in Gig.vs}
    ig_top = sorted(ig_at, key=lambda v: -ig_rank[ig_at[v]])[:100]
    shared = len(set(ig_top) & {v for v, _ in sorted(rank.items(), key=lambda kv: -kv[1])[:100]})
    far = max(abs(rank[v] - ig_rank[ig_at[v]]) for v in ig_at)
    c.check("nearly the same top 100 pages as igraph", shared >= 95,
            f"{shared} of 100 shared; igraph is {far:.0e} from the converged answer, we are {worst:.0e}")

    # ---- pages nobody can arrive at, and pages that lead nowhere
    _, out = c.time_it("orphans", "bloodgraph", lambda: c.bg("degree", G, "--in", "--format", "csv"), reps=3)
    into = {}
    for line in out.strip().split("\n")[1:]:
        v, d = line.rsplit(",", 1)
        into[int(v)] = int(d)
    orphans = [v for v, d in into.items() if d == 0]
    c.fact("orphans", len(orphans))
    c.time_it("orphans", "networkx", lambda: [v for v, d in Gnx.in_degree() if d == 0], reps=1)
    c.time_it("orphans", "igraph", lambda: [i for i, d in enumerate(Gig.indegree()) if d == 0], reps=3)
    c.check("the same orphan pages as NetworkX", set(orphans) == {v for v, d in Gnx.in_degree() if d == 0},
            f"{len(orphans):,} pages")

    # ---- how far is every page from the front page?
    _, out = c.time_it("hops-from-home", "bloodgraph",
                       lambda: c.bg("bfs", G, "--from", home_id(title), "--format", "csv"), reps=3)
    hops = {}
    for line in out.strip().split("\n")[1:]:
        v, d = line.rsplit(",", 1)
        hops[int(v)] = int(d)
    c.time_it("hops-from-home", "networkx",
              lambda: nx.single_source_shortest_path_length(Gnx, home_id(title)), reps=1)
    c.time_it("hops-from-home", "igraph",
              lambda: Gig.distances(source=Gig.vs.find(name=str(home_id(title))).index, mode="out"), reps=3)
    far = sum(1 for d in hops.values() if d > 3)
    c.fact("reachable_from_home", len(hops))
    c.fact("more_than_three_clicks", far)
    c.fact("unreachable_from_home", int(info["vertices"]) - len(hops))
    counts = {}
    for d in hops.values():
        counts[d] = counts.get(d, 0) + 1
    c.answer("hops-from-home", ["Clicks from the front page", "Pages"],
             [[k, f"{counts[k]:,}"] for k in sorted(counts) if k <= 6])

    # ---- where would a link from the front page go furthest?
    section = [v for v, n in title.items() if n.startswith("List of")][:50]
    _, _ = c.time_it("what-a-link-would-do", "bloodgraph",
                     lambda: g.pagerank(personalization=section[:20], threads=8), reps=3,
                     note="20 pages seeded")
    c.time_it("what-a-link-would-do", "igraph",
              lambda: Gig.personalized_pagerank(reset_vertices=[Gig.vs.find(name=str(v)).index for v in section[:20]]),
              reps=1, note="20 pages seeded")
    c.time_it("what-a-link-would-do", "networkx",
              lambda: nx.pagerank(Gnx, personalization={v: 1.0 for v in section[:20]}), reps=1,
              note="20 pages seeded")

    # ---- the whole profile of the site, in one command
    c.time_it("profile", "bloodgraph",
              lambda: c.bg("analyze", G, "--algorithms", "degree,pagerank,kcore,components"), reps=1,
              note="four measures, one pass over the file")


def home_id(title):
    for v, n in title.items():
        if n == "Main Page":
            return v
    return min(title)


if __name__ == "__main__":
    main()
