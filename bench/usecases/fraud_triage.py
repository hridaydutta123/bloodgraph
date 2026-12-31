#!/usr/bin/env python3
"""Case: triaging suspicious transactions.

The Elliptic dataset: 203,769 Bitcoin transactions, 234,355 payments between them, 166 features
per transaction and a label for a fifth of them. Two things a compliance team does with it:

1. Triage. A few transactions are known to be criminal. Which of the unlabelled ones around
   them deserve a look first? Importance is spread from the known ones and the rest are ranked.
2. Modelling. Do measures taken from the network make the detector better?

The second answer here is "hardly", and the page says so.
"""
import os, random, statistics, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as c

E = c.DATA / "elliptic"
EDGES = c.WORK / "elliptic.csv"
G = c.WORK / "elliptic.bgraph"
NCOL = c.WORK / "elliptic.ncol"
TOP = 100


def main():
    c.start("fraud-triage")
    import bloodgraph as bg
    import networkx as nx
    import igraph
    import pandas as pd

    with open(E / "elliptic_txs_edgelist.csv") as f, open(EDGES, "w") as o, open(NCOL, "w") as n:
        next(f)
        for line in f:
            o.write(line.replace("\r", ""))
            n.write(line.replace(",", " ").replace("\r", ""))

    c.time_it("load", "bloodgraph", lambda: c.bg("import", EDGES, "-o", G, "--simple"))
    _, Gnx = c.time_it("load", "networkx", lambda: nx.read_edgelist(EDGES, delimiter=",", nodetype=int), reps=1)
    _, Gig = c.time_it("load", "igraph", lambda: igraph.Graph.Read_Ncol(str(NCOL), directed=False), reps=1,
                       note="from a space-separated copy, the format igraph reads fastest")
    g = bg.read(G)
    c.fact("transactions", len(g))
    c.fact("payments", sum(1 for _ in open(EDGES)))

    labels = pd.read_csv(E / "elliptic_txs_classes.csv")
    steps = pd.read_csv(E / "elliptic_txs_features.csv", header=None, usecols=[0, 1], names=["txId", "step"])
    known = labels.merge(steps, on="txId")
    known["step"] = known["step"].astype(int)
    known = known[known["class"] != "unknown"]
    illicit = set(known[known["class"] == "1"].txId)
    c.fact("labelled", len(known))
    c.fact("known_criminal", len(illicit))
    c.fact("batches", known["step"].nunique())

    # ---- 1. triage: half of a batch's known-criminal transactions, find the rest
    batches = []
    for step in sorted(set(known["step"])):
        ids = set(known[known["step"] == step].txId)
        bad = sorted(illicit & ids)
        if len(bad) >= 20:
            r = random.Random(int(step))
            shuffled = list(bad)
            r.shuffle(shuffled)
            batches.append((ids, set(shuffled[:len(bad) // 2]), set(shuffled[len(bad) // 2:])))
    c.fact("batches_used", len(batches))

    def triage_bg():
        return [g.pagerank(personalization=list(seeds), threads=8) for _, seeds, _ in batches]

    def triage_nx():
        return [nx.pagerank(Gnx, personalization={v: 1.0 for v in seeds}) for _, seeds, _ in batches]

    ig_at = {v["name"]: v.index for v in Gig.vs}

    def triage_ig():
        return [dict(zip((int(x) for x in Gig.vs["name"]),
                         Gig.personalized_pagerank(reset_vertices=[ig_at[str(v)] for v in seeds])))
                for _, seeds, _ in batches]

    _, by_bg = c.time_it("triage", "bloodgraph", triage_bg, reps=2, note=f"{len(batches)} batches")
    c.time_it("triage", "igraph", triage_ig, reps=1, note=f"{len(batches)} batches")
    _, by_nx = c.time_it("triage", "networkx", triage_nx, reps=1, note=f"{len(batches)} batches")

    found, luck = [], []
    for (ids, seeds, hidden), scores in zip(batches, by_bg):
        order = [v for v, s in sorted(scores.items(), key=lambda kv: -kv[1]) if v in ids and v not in seeds and s > 0]
        k = min(TOP, len(order))
        found.append(sum(v in hidden for v in order[:k]) / k)
        luck.append(len(hidden) / len(ids - seeds))
    c.fact("precision_at_100", statistics.mean(found))
    c.fact("precision_at_100_by_luck", statistics.mean(luck))
    c.fact("triage_lift", statistics.mean(found) / statistics.mean(luck))

    # NetworkX stops early by default, so the comparison is with NetworkX run to convergence.
    worst, loose = 0.0, 0.0
    for i in range(5):
        seeds = batches[i][1]
        tight = nx.pagerank(Gnx, personalization={v: 1.0 for v in seeds}, tol=1e-14, max_iter=50000)
        worst = max(worst, max(abs(by_bg[i][v] - tight[v]) for v in tight))
        loose = max(loose, max(abs(by_nx[i][v] - tight[v]) for v in tight))
    c.check("the same scores as NetworkX run to convergence", worst < 1e-6, f"largest difference {worst:.1g}")
    c.fact("bloodgraph_gap", worst)
    c.fact("networkx_default_gap", loose)

    # ---- 2. measures of the network, for every transaction
    def features_bg():
        d = g.degree()
        return (d, g.pagerank(threads=8), g.core_numbers(threads=8), g.vertex_triangles(threads=8),
                {v: len(s) for s in g.component_sets(threads=8) for v in s})

    def features_nx():
        return (dict(Gnx.degree()), nx.pagerank(Gnx), nx.core_number(Gnx), nx.triangles(Gnx),
                {v: len(s) for s in nx.connected_components(Gnx) for v in s})

    def features_ig():
        tri = [0] * Gig.vcount()
        for a, b, d in Gig.list_triangles():
            tri[a] += 1; tri[b] += 1; tri[d] += 1
        return (Gig.degree(), Gig.pagerank(), Gig.coreness(), tri,
                [len(x) for x in Gig.connected_components()])

    _, mine = c.time_it("features", "bloodgraph", features_bg, reps=3,
                        note="degree, PageRank, k-core, triangles, group size")
    c.time_it("features", "igraph", features_ig, reps=1, note="the same five")
    _, theirs = c.time_it("features", "networkx", features_nx, reps=1, note="the same five")
    for i, what in enumerate(("degree", "PageRank", "k-core", "triangles", "group size")):
        if what == "PageRank":
            continue
        c.check(f"the same {what} as NetworkX", dict(mine[i]) == dict(theirs[i]))

    # ---- 3. does the network make the detector better?
    try:
        from sklearn.ensemble import RandomForestClassifier
        from sklearn.metrics import precision_recall_fscore_support
    except ImportError:
        return
    feat = pd.read_csv(E / "elliptic_txs_features.csv", header=None)
    feat.columns = ["txId", "step"] + [f"f{i}" for i in range(165)]
    df = feat.merge(labels, on="txId")
    df = df[df["class"] != "unknown"].copy()
    df["y"] = (df["class"] == "1").astype(int)
    degree, rank, core, tri, size = mine
    extra = pd.DataFrame({"txId": list(degree), "degree": list(degree.values()),
                          "pagerank": [rank[v] for v in degree], "core": [core[v] for v in degree],
                          "triangles": [tri[v] for v in degree], "group": [size[v] for v in degree]})
    df = df.merge(extra, on="txId")
    train, test = df[df.step <= 34], df[df.step > 34]
    given = ["step"] + [f"f{i}" for i in range(165)]
    added = ["degree", "pagerank", "core", "triangles", "group"]
    rows = []
    for key, name, cols in (("given", "The 166 features in the file", given),
                            ("both", "With the five network measures", given + added),
                            ("graph", "The network measures alone", ["step"] + added)):
        model = RandomForestClassifier(n_estimators=150, n_jobs=16, random_state=0).fit(train[cols], train.y)
        p, r, f, _ = precision_recall_fscore_support(test.y, model.predict(test[cols]), average="binary")
        rows.append([name, f"{p:.3f}", f"{r:.3f}", f"{f:.3f}"])
        c.fact("f1_" + key, f)
    c.answer("model", ["What the detector sees", "Precision", "Recall", "F1"], rows,
             note="criminal transactions in later batches, a random forest trained on the earlier ones")


if __name__ == "__main__":
    main()
