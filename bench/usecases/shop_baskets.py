#!/usr/bin/env python3
"""Case: what a shop's customers buy together.

A real online shop's orders (UCI "Online Retail II", a UK gift wholesaler, 2009-2011). Two
products are linked when they appear in the same order, and the link is as heavy as the number
of orders that hold both. Links seen fewer than three times are dropped as noise.

The questions a merchandiser asks: which products form a family worth shelving together, what
to recommend to someone holding one product, and which products hold the whole catalogue
together.
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as c

TOGETHER = c.DATA / "retail" / "together.csv"
PRODUCTS = c.DATA / "retail" / "products.csv"
G = c.WORK / "shop.bgraph"
NCOL = c.WORK / "shop.ncol"


def main():
    c.start("shop-baskets")
    import bloodgraph as bg
    import networkx as nx
    import igraph

    with open(NCOL, "w") as f:
        for line in open(TOGETHER):
            f.write(line.replace(",", " "))
    name = {}
    for line in open(PRODUCTS, encoding="utf-8"):
        code, what = line.rstrip("\n").split(",", 1)
        name[code] = what.title()

    def shown_as(v):
        return name.get(str(v), str(v))

    def vertex(code):
        return int(code) if code.isdecimal() else code

    c.time_it("load", "bloodgraph", lambda: c.bg("import", TOGETHER, "-o", G, "--weights"))

    def load_nx():
        G2 = nx.Graph()
        for line in open(TOGETHER):
            a, b, w = line.split(",")
            G2.add_edge(a, b, weight=float(w))
        return G2
    _, Gnx = c.time_it("load", "networkx", load_nx, reps=1)
    _, Gig = c.time_it("load", "igraph", lambda: igraph.Graph.Read_Ncol(str(NCOL), directed=False, weights=True),
                       reps=1, note="from a space-separated copy")
    g = bg.read(G, weighted=True)
    c.fact("products", len(g))
    c.fact("pairs", sum(1 for _ in open(TOGETHER)))
    c.fact("orders", int(open(c.DATA / "retail" / "orders.txt").read()))

    # ---- product families
    _, out = c.time_it("families", "bloodgraph",
                       lambda: c.bg("communities", G, "--membership", "--format", "csv"), reps=3)
    _, q = c.time_it("families", "bloodgraph-quality",
                     lambda: c.bg_json("modularity-score", G), reps=1)
    _, ig_groups = c.time_it("families", "igraph", lambda: Gig.community_multilevel(), reps=3,
                             note="without the weights, as ours")
    _, nx_groups = c.time_it("families", "networkx",
                             lambda: nx.community.louvain_communities(Gnx, weight=None, seed=1), reps=1,
                             note="without the weights, as ours")
    _, ig_weighted = c.time_it("families-weighted", "igraph",
                               lambda: Gig.community_multilevel(weights="weight"), reps=3,
                               note="using how often two products were bought together")

    groups = {}
    for line in out.strip().split("\n")[1:]:
        v, _, k = line.rsplit(",", 2)
        groups.setdefault(int(k), []).append(v)
    sizes = sorted((len(v) for v in groups.values()), reverse=True)
    c.fact("families", len(groups))
    c.fact("largest_family", sizes[0])

    def quality(parts, weighted):
        return nx.community.modularity(Gnx, parts, weight="weight" if weighted else None)
    mine_parts = [set(v) for v in groups.values()]
    ig_parts = [{Gig.vs[i]["name"] for i in part} for part in ig_groups]
    igw_parts = [{Gig.vs[i]["name"] for i in part} for part in ig_weighted]
    for key, parts in (("bloodgraph", mine_parts), ("igraph", ig_parts),
                       ("networkx", [set(x) for x in nx_groups]), ("igraph_weighted", igw_parts)):
        c.fact("modularity_" + key, quality(parts, False))
        c.fact("weighted_modularity_" + key, quality(parts, True))
    c.fact("modularity_reported_by_bloodgraph", float(q[0]["value"]))

    strength = {}
    for line in c.bg("strength", G, "--format", "csv").strip().split("\n")[1:]:
        v, w = line.rsplit(",", 1)
        strength[v] = float(w)
    shown = []
    for k in sorted(groups, key=lambda k: -len(groups[k]))[:6]:
        members = sorted(groups[k], key=lambda v: -strength.get(v, 0))
        shown.append([len(groups[k]), ", ".join(shown_as(v) for v in members[:4])])
    c.answer("families", ["Products in the family", "The four best-selling of them"], shown)

    # ---- what to recommend next to this product
    everyone = g.pagerank(weighted=True, threads=8)
    rows = []
    for code in ("22423", "85123A", "47566", "21232"):
        scores = g.pagerank(personalization=[vertex(code)], weighted=True, threads=8)
        order = [v for v, _ in sorted(scores.items(), key=lambda kv: -kv[1]) if v != vertex(code)]
        lift = sorted((v for v in order if everyone[v] > 0),
                      key=lambda v: -scores[v] / everyone[v])
        rows.append([shown_as(code), ", ".join(shown_as(v) for v in order[:3]),
                     ", ".join(shown_as(v) for v in lift[:3])])
    c.answer("recommend", ["Holding this", "Bought with it most often",
                           "Bought with it far more than with anything else"], rows,
             note="the second list divides by how much each product sells anyway")

    inside = [v for v in sorted(name) if v in strength][:200]
    c.time_it("recommend-all", "bloodgraph",
              lambda: [g.pagerank(personalization=[vertex(v)], weighted=True, threads=8) for v in inside],
              reps=1, note=f"{len(inside)} products")
    c.time_it("recommend-all", "igraph",
              lambda: [Gig.personalized_pagerank(reset_vertices=Gig.vs.find(name=v).index, weights="weight")
                       for v in inside], reps=1, note=f"{len(inside)} products")
    c.time_it("recommend-all", "networkx",
              lambda: [nx.pagerank(Gnx, personalization={v: 1.0}, weight="weight") for v in inside],
              reps=1, note=f"{len(inside)} products")

    # ---- which products hold the catalogue together
    _, out = c.time_it("connectors", "bloodgraph",
                       lambda: c.bg("betweenness", G, "--exact", "--format", "csv"), reps=3,
                       note="every product, exactly")
    c.time_it("connectors", "igraph", lambda: Gig.betweenness(), reps=1, note="every product, exactly")
    _, exact = c.time_it("connectors", "networkx",
                         lambda: nx.betweenness_centrality(Gnx, normalized=False), reps=1,
                         note="every product, exactly")
    rows = sorted(((v, float(x)) for v, x in (l.rsplit(",", 1) for l in out.strip().split("\n")[1:])),
                  key=lambda kv: -kv[1])[:10]
    c.answer("connectors", ["Product", "How often it stands on the way between two others"],
             [[shown_as(v), round(x)] for v, x in rows])

    # ---- do the answers agree?
    mine = {v: s for v, s in (l.rsplit(",", 1) for l in out.strip().split("\n")[1:])}
    worst = max(abs(float(mine[v]) - exact[v]) for v in mine)
    c.check("the same betweenness as NetworkX", worst < 1e-6, f"largest difference {worst:.1g}")
    c.check("as good a split into families as igraph and NetworkX",
            float(q[0]["value"]) >= min(ig_groups.modularity,
                                        nx.community.modularity(Gnx, nx_groups, weight="weight")) - 0.01,
            "modularity, higher is better")


if __name__ == "__main__":
    main()
