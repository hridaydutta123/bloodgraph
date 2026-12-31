#!/usr/bin/env python3
"""Case: finding new candidate genes for a disease.

The method is the standard one in network medicine: start from the genes already known to be
involved in a disease, let importance spread through the protein interaction network
(personalized PageRank), and read off the genes that score highest. Here it is checked the way a
lab would check it: half of the known genes are hidden, and we see how high the hidden ones come
back. The sweep runs over 259 diseases, because that is what a real screen looks like.

Network: STRING v12.0, human, links with a confidence of 700 or more.
Diseases: DisGeNET disease-gene associations (SNAP DG-AssocMiner).
"""
import os, random, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as c

LINKS = c.DATA / "string" / "links700.csv"
DISEASES = c.DATA / "disease" / "disease_genes.csv"
TOP = 100


def load_diseases(known):
    out = []
    for line in open(DISEASES, encoding="utf-8"):
        cid, name, genes = line.rstrip("\n").split(",", 2)
        genes = [g for g in genes.split() if g in known]
        if len(genes) >= 20:
            out.append((cid, name, sorted(genes)))
    return out


def split(genes, seed):
    r = random.Random(seed)
    g = list(genes)
    r.shuffle(g)
    half = len(g) // 2
    return set(g[:half]), set(g[half:])   # seeds, hidden


def where(scores, seeds, hidden, every):
    """The place of every hidden gene in this ranking. Genes with no score sit at the bottom."""
    ranked = [v for v, s in sorted(scores.items(), key=lambda kv: -kv[1]) if v not in seeds and s > 0]
    place = {v: i for i, v in enumerate(ranked, 1)}
    last = len(every) - len(seeds)
    return [place.get(v, last) for v in hidden]


def mean(xs):
    return sum(xs) / len(xs)


def main():
    c.start("disease-genes")
    import bloodgraph as bg
    import networkx as nx
    import igraph

    _, g = c.time_it("load", "bloodgraph", lambda: bg.read(LINKS, weighted=True), reps=3)
    known = set(g.degree())
    cases = load_diseases(known)
    c.fact("proteins", len(g))
    c.fact("links", sum(1 for _ in open(LINKS)))
    c.fact("diseases", len(cases))
    c.fact("disease_genes", sum(len(x[2]) for x in cases))

    def load_nx():
        G = nx.Graph()
        for line in open(LINKS):
            a, b, w = line.split(",")
            G.add_edge(a, b, weight=float(w))
        return G
    _, Gnx = c.time_it("load", "networkx", load_nx, reps=1)
    _, Gig = c.time_it("load", "igraph",
                       lambda: igraph.Graph.TupleList((
                           (lambda l: (l[0], l[1], float(l[2])))(line.split(","))
                           for line in open(LINKS)), weights=True), reps=1, note="weights kept")
    ig_name = {v["name"]: v.index for v in Gig.vs}

    # ---- the sweep: one personalized PageRank per disease
    seeds = {cid: split(genes, i)[0] for i, (cid, _, genes) in enumerate(cases)}

    def sweep_bg():
        return {cid: g.pagerank(personalization=list(s), weighted=True, threads=8) for cid, s in seeds.items()}

    def sweep_nx():
        return {cid: nx.pagerank(Gnx, personalization={v: 1.0 for v in s}, weight="weight")
                for cid, s in seeds.items()}

    def sweep_ig():
        return {cid: dict(zip(Gig.vs["name"],
                              Gig.personalized_pagerank(reset_vertices=[ig_name[v] for v in s],
                                                        weights="weight", directed=False)))
                for cid, s in seeds.items()}

    t_bg, by_bg = c.time_it("sweep", "bloodgraph", sweep_bg, reps=2, note=f"{len(cases)} diseases")
    t_ig, by_ig = c.time_it("sweep", "igraph", sweep_ig, reps=1, note=f"{len(cases)} diseases")
    t_nx, by_nx = c.time_it("sweep", "networkx", sweep_nx, reps=1, note=f"{len(cases)} diseases")
    c.fact("seconds_per_disease_bloodgraph", t_bg / len(cases))

    # ---- does it work? the hidden genes, against two simpler ways of guessing
    degree = g.degree()
    places = {k: [] for k in ("spread", "partners", "links")}
    rows = []
    for i, (cid, name, genes) in enumerate(cases):
        s, hidden = split(genes, i)
        partners = {}
        for v in s:
            for w, e in Gnx[v].items():
                partners[w] = partners.get(w, 0) + e["weight"]
        got = {"spread": where(by_bg[cid], s, hidden, known),
               "partners": where(partners, s, hidden, known),
               "links": where(degree, s, hidden, known)}
        for k, v in got.items():
            places[k].append(v)
        rows.append((name, len(genes), sum(p <= TOP for p in got["spread"]) / len(hidden),
                     sorted(got["spread"])[len(hidden) // 2]))

    for k, lists in places.items():
        flat = sorted(p for l in lists for p in l)
        c.fact(f"recall_100_{k}", mean([sum(p <= 100 for p in l) / len(l) for l in lists]))
        c.fact(f"recall_500_{k}", mean([sum(p <= 500 for p in l) / len(l) for l in lists]))
        c.fact(f"median_rank_{k}", flat[len(flat) // 2])
        c.fact(f"mean_rank_{k}", mean(flat))
    best = sorted(rows, key=lambda r: -r[2])[:10]
    c.answer("found", ["Disease", "Known genes", "Hidden found in the top 100", "Middle one's place"],
             [[n, k, f"{r:.0%}", m] for n, k, r, m in best])

    # ---- do the scores agree with NetworkX?
    worst, loose = 0.0, 0.0
    for cid in list(seeds)[:20]:
        tight = nx.pagerank(Gnx, personalization={v: 1.0 for v in seeds[cid]}, weight="weight",
                            tol=1e-12, max_iter=10000)
        worst = max(worst, max(abs(by_bg[cid][v] - tight[v]) for v in tight))
        loose = max(loose, max(abs(by_nx[cid][v] - tight[v]) for v in tight))
    c.check("the same scores as NetworkX run to convergence", worst < 1e-6, f"largest difference {worst:.1g}")
    c.fact("networkx_default_gap", loose)
    c.fact("bloodgraph_gap", worst)
    overlap = []
    for cid in list(seeds)[:20]:
        top_bg = {v for v, _ in sorted(by_bg[cid].items(), key=lambda kv: -kv[1])[:TOP]}
        top_ig = {v for v, _ in sorted(by_ig[cid].items(), key=lambda kv: -kv[1])[:TOP]}
        overlap.append(len(top_bg & top_ig) / TOP)
    c.check("the same top 100 genes as igraph", mean(overlap) > 0.95, f"{mean(overlap):.0%} shared")


if __name__ == "__main__":
    main()
