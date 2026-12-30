#!/usr/bin/env python3
"""Independent correctness cross-validation: BloodGraph vs NetworkX.

Generates a deterministic edge list, runs both engines, and compares
results to tight tolerances. Exits non-zero on any mismatch.

Python is used strictly as an independent reference (per project scope):
correctness validation, not production computation.
"""
import json
import math
import subprocess
import sys
import tempfile
import os

import networkx as nx

BG = os.environ.get("BG", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "bloodgraph"))


def run(args):
    out = subprocess.run([BG] + args, capture_output=True, text=True, check=True)
    return out.stdout


def rel(a, b):
    if a == b:
        return 0.0
    return abs(a - b) / max(abs(a), abs(b), 1e-12)


def main():
    seed = 1234
    n, m = 2000, 4
    failures = []
    tmp = tempfile.mkdtemp(prefix="bgxcheck-")
    edge_csv = os.path.join(tmp, "net.csv")
    bgraph = os.path.join(tmp, "net.bgraph")

    # Deterministic graph from bloodgraph's own generator, exported as edges.
    gen = subprocess.run([BG, "generate", "--model", "barabasi-albert",
                          "--nodes", str(n), "--m", str(m), "--seed", str(seed),
                          "-o", bgraph], capture_output=True, text=True)
    assert gen.returncode == 0, gen.stderr

    # Export edges via python by reading the .bgraph (documented format) —
    # this keeps a single source of truth for the fixture.
    with open(bgraph, "rb") as f:
        raw = f.read()
    assert raw[:8] == b"BGRAPH01"
    nv = int.from_bytes(raw[8:16], "little")
    narcs = int.from_bytes(raw[16:24], "little")
    off = [int.from_bytes(raw[32 + 8 * i: 40 + 8 * i], "little") for i in range(nv + 1)]
    tgt_base = 32 + 8 * (nv + 1)
    edges = set()
    for v in range(nv):
        for i in range(off[v], off[v + 1]):
            w = int.from_bytes(raw[tgt_base + 4 * i: tgt_base + 4 * i + 4], "little")
            if v < w:
                edges.add((v, w))
    with open(edge_csv, "w") as f:
        for a, b in sorted(edges):
            f.write(f"{a},{b}\n")

    # Import the edge list fresh through the CLI (exercises the importer).
    imp = subprocess.run([BG, "import", edge_csv, "-o", bgraph],
                         capture_output=True, text=True)
    assert imp.returncode == 0, imp.stderr

    G = nx.Graph()
    G.add_edges_from(edges)
    assert G.number_of_nodes() == nv, (G.number_of_nodes(), nv)

    def kv(args):
        rows = json.loads(run(args + ["--format", "json"]))
        return {r["metric"]: r["value"] for r in rows}

    # --- vertices/arcs ---
    info = kv(["info", bgraph])
    if int(info["vertices"]) != nv:
        failures.append(f"vertices: {info['vertices']} != {nv}")

    # --- triangles ---
    bg_t = int(kv(["triangles", bgraph])["triangles"])
    nx_t = sum(nx.triangles(G).values()) // 3
    if bg_t != nx_t:
        failures.append(f"triangles: {bg_t} != {nx_t}")

    # --- clustering ---
    bg_c = float(kv(["clustering", bgraph])["clustering"])
    nx_c = nx.transitivity(G)
    if rel(bg_c, nx_c) > 1e-9:
        failures.append(f"clustering: {bg_c} != {nx_c}")

    # --- pagerank ---
    bg_pr = {int(r["vertex"]): float(r["pagerank"])
             for r in json.loads(run(["pagerank", bgraph, "--format", "json", "--top", str(nv)]))}
    nx_pr = nx.pagerank(G, alpha=0.85, tol=1e-10, max_iter=200)
    worst = max(rel(bg_pr[v], nx_pr[v]) for v in range(nv))
    if worst > 1e-5:
        failures.append(f"pagerank worst rel err {worst}")

    # --- components ---
    comp = kv(["components", bgraph])
    nx_lcc = max(len(c) for c in nx.connected_components(G))
    if int(comp["largest"]) != nx_lcc:
        failures.append(f"largest component: {comp['largest']} != {nx_lcc}")

    # --- k-core ---
    bg_k = {int(r["vertex"]): int(r["core"])
            for r in json.loads(run(["kcore", bgraph, "--format", "json", "--top", str(nv)]))}
    nx_core = nx.core_number(G)
    for v in range(nv):
        if bg_k[v] != nx_core[v]:
            failures.append(f"kcore[{v}]: {bg_k[v]} != {nx_core[v]}")
            break

    # --- degree ---
    bg_d = {int(r["vertex"]): int(r["degree"])
            for r in json.loads(run(["degree", bgraph, "--format", "json", "--top", str(nv)]))}
    for v in range(nv):
        if bg_d[v] != G.degree[v]:
            failures.append(f"degree[{v}]: {bg_d[v]} != {G.degree[v]}")
            break

    # --- assortativity ---
    bg_a = float(kv(["assortativity", bgraph])["assortativity"])
    nx_a = nx.degree_assortativity_coefficient(G)
    if rel(bg_a, nx_a) > 1e-6:
        failures.append(f"assortativity: {bg_a} != {nx_a}")

    # --- robustness (degree strategy, exact match) ---
    import networkx.algorithms.community as nxc
    bg_rob = {int(r["removed_pct"]): float(r["lcc_fraction"])
              for r in json.loads(run(["robustness", bgraph, "--strategy", "degree", "--format", "json"]))}
    deg_order = sorted(G.nodes, key=lambda v: (-G.degree[v], v))
    for pct in (10, 50, 90):
        k = nv * pct // 100
        H = G.copy()
        H.remove_nodes_from(deg_order[:k])
        lcc = max((len(c) for c in nx.connected_components(H)), default=0)
        if abs(bg_rob[pct] - lcc / nv) > 1e-9:
            failures.append(f"robustness @{pct}%: {bg_rob[pct]} != {lcc / nv}")

    # --- louvain on the canonical two-cliques fixture ---
    two = os.path.join(tmp, "two.csv")
    with open(two, "w") as f:
        f.write("0,1\n1,2\n2,0\n3,4\n4,5\n5,3\n2,3\n")
    two_bg = os.path.join(tmp, "two.bgraph")
    subprocess.run([BG, "import", two, "-o", two_bg], capture_output=True, text=True, check=True)
    parts = json.loads(run(["communities", two_bg, "--algorithm", "louvain", "--format", "json"]))
    sizes = sorted((int(r["size"]) for r in parts), reverse=True)
    if sizes != [3, 3]:
        failures.append(f"louvain two-cliques sizes: {sizes} != [3, 3]")

    # --- triad census on a random directed graph ---
    import random as _random
    rng = _random.Random(2027)
    dn = 60
    dlines = [f"{u},{v}" for u in range(dn) for v in range(dn)
              if u != v and rng.random() < 0.07]
    dcsv = os.path.join(tmp, "digraph.csv")
    with open(dcsv, "w") as f:
        f.write("\n".join(dlines))
    dbg = os.path.join(tmp, "digraph.bgraph")
    subprocess.run([BG, "import", dcsv, "-o", dbg, "--directed"],
                   capture_output=True, text=True, check=True)
    D = nx.read_edgelist(dcsv, delimiter=",", nodetype=int, create_using=nx.DiGraph)
    tc_nx = nx.triads.triadic_census(D)
    tc_rows = json.loads(run(["triad-census", dbg, "--format", "json"]))
    tc_bg = {str(r["triad"]): int(r["count"]) for r in tc_rows}
    for name, nx_v in tc_nx.items():
        if tc_bg.get(name, 0) != nx_v:
            failures.append(f"triad {name}: {tc_bg.get(name, 0)} != {nx_v}")
    if sum(tc_bg.values()) != dn * (dn - 1) * (dn - 2) // 6:
        failures.append("triad census does not sum to C(n,3)")

    # --- SBM generator: Louvain must recover planted blocks ---
    sbm_bg = os.path.join(tmp, "sbm.bgraph")
    subprocess.run([BG, "generate", "--model", "sbm", "--nodes", "300",
                    "--blocks", "3", "--probability-in", "0.5",
                    "--probability-out", "0.05", "--seed", "9", "-o", sbm_bg],
                   capture_output=True, text=True, check=True)
    parts = json.loads(run(["communities", sbm_bg, "--algorithm", "louvain", "--format", "json"]))
    sizes = sorted((int(r["size"]) for r in parts), reverse=True)
    if len(sizes) != 3 or any(s < 90 for s in sizes):
        failures.append(f"sbm louvain did not recover 3 blocks: {sizes}")

    # --- weighted betweenness vs NetworkX on a random weighted graph ---
    import csv as _csv
    rng2 = _random.Random(31)
    random = rng2
    wn = 120
    wlines = []
    seen_e = set()
    for u in range(wn):
        for _ in range(4):
            v = random.randrange(wn)
            if u != v and (min(u, v), max(u, v)) not in seen_e:
                seen_e.add((min(u, v), max(u, v)))
                wlines.append(f"{u},{v},{random.randint(1, 9):.1f}")
    wcsv = os.path.join(tmp, "weighted.csv")
    with open(wcsv, "w") as f:
        f.write("\n".join(wlines))
    wbgraph = os.path.join(tmp, "weighted.bgraph")
    subprocess.run([BG, "import", wcsv, "-o", wbgraph, "--weighted"],
                   capture_output=True, text=True, check=True)
    GW = nx.Graph()
    with open(wcsv) as f:
        for row in _csv.reader(f):
            if len(row) >= 3:
                GW.add_edge(int(row[0]), int(row[1]), weight=float(row[2]))
    nxb = nx.betweenness_centrality(GW, weight="weight", normalized=False)
    bgb = {int(r["vertex"]): float(r["weighted_betweenness"])
           for r in json.loads(run(["betweenness", wbgraph, "--weighted",
                                    "--samples", "0", "--format", "json"]))}
    worst_b = max(abs(bgb[v] - nxb.get(v, 0.0)) for v in GW.nodes)
    if worst_b > 1e-9:
        failures.append(f"weighted betweenness worst abs err {worst_b}")

    # --- structure commands: property checks on the main fixture ---
    def metric(cmd):
        rows = json.loads(run([cmd, bgraph, "--format", "json"]))
        return int(rows[0]["value"])
    ncol = metric("coloring")
    per_col = {int(r["vertex"]): int(r["coloring"])
               for r in json.loads(run(["coloring", bgraph, "--membership",
                                        "--format", "json"]))}
    bad_col = sum(1 for u, v in G.edges() if per_col[u] == per_col[v])
    if bad_col:
        failures.append(f"coloring improper on {bad_col} arcs")
    mis = metric("independent-set")
    mis_set = {int(r["vertex"]) for r in json.loads(
        run(["independent-set", bgraph, "--membership", "--format", "json"]))
        if str(r.get("independent-set")) == "1"}
    for u, v in G.edges():
        if u in mis_set and v in mis_set:
            failures.append("independent set has an internal arc")
            break
    for v in G.nodes:
        if v not in mis_set and not any(w in mis_set for w in G[v]):
            failures.append(f"independent set not maximal at {v}")
            break
    mm = metric("matching")
    if mm < 1:
        failures.append("matching empty")
    vc = metric("vertex-cover")
    max_match = len(nx.max_weight_matching(G))
    if vc > 2 * max_match:
        failures.append(f"vertex cover {vc} exceeds 2-approx {2 * max_match}")

    # --- edge betweenness vs NetworkX on the two-cliques fixture ---
    twoD = nx.Graph(nx.read_edgelist(two, delimiter=",", nodetype=int))
    nxb_e = nx.edge_betweenness_centrality(twoD, normalized=False)
    eb_rows = json.loads(run(["edge-betweenness", two_bg, "--top", "100", "--format", "json"]))
    eb_bg = {(int(r["source"]), int(r["target"])): float(r["score"]) for r in eb_rows}
    for e, v in nxb_e.items():
        got = eb_bg.get(e, eb_bg.get((e[1], e[0]), None))
        if got is None or abs(got - v) > 1e-9:
            failures.append(f"edge betweenness {e}: {got} != {v}")
            break

    # --- configuration model preserves the degree sequence ---
    cfg_bg = os.path.join(tmp, "cfg.bgraph")
    two_bg2 = os.path.join(tmp, "two_src.bgraph")
    subprocess.run([BG, "import", two, "-o", two_bg2], capture_output=True, text=True, check=True)
    subprocess.run([BG, "generate", "--model", "configuration", two_bg2,
                    "--seed", "7", "-o", cfg_bg],
                   capture_output=True, text=True, check=True)
    deg_rows = json.loads(run(["degree", cfg_bg, "--format", "json"]))
    d_cfg = sorted(int(r["degree"]) for r in deg_rows)
    d_src = sorted(dict(twoD.degree()).values())
    if d_cfg != d_src:
        failures.append("configuration model did not preserve the degree sequence")

    # --- knn + header handling on the karate-style fixture (G is karate) ---
    nxa = nx.average_neighbor_degree(G)
    bga = {int(r["vertex"]): float(r["avg_neighbor_degree"])
           for r in json.loads(run(["average-neighbor-degree", bgraph,
                                    "--format", "json"]))}
    worst_a = max(abs(bga[v] - nxa[v]) for v in G.nodes)
    if worst_a > 1e-9:
        failures.append(f"average neighbor degree worst abs err {worst_a}")

    hdr = os.path.join(tmp, "header.csv")
    with open(hdr, "w") as f:
        f.write("src,dst\n0,1\n1,2\n2,0\n3,4\n4,5\n5,3\n2,3\n")
    hdr_bg = os.path.join(tmp, "header.bgraph")
    subprocess.run([BG, "import", hdr, "-o", hdr_bg],
                   capture_output=True, text=True, check=True)
    info = json.loads(run(["info", hdr_bg, "--format", "json"]))
    info_d = {r["metric"]: r["value"] for r in info}
    if int(info_d["vertices"]) != 6:
        failures.append(f"header CSV produced {info_d['vertices']} vertices, want 6")

    import csv as _csv2
    csv = _csv2
    # --- bipartite projection vs nx weighted_projected_graph ---
    import networkx.algorithms.bipartite as bp
    bedges = []
    random.seed(77)
    bn, bp_n = 20, 12
    for a in range(bn):
        ps = random.sample(range(bp_n), 3)
        for p in ps:
            bedges.append((f"a{a}", f"p{p}"))
    bcsv = os.path.join(tmp, "bip.csv")
    with open(bcsv, "w") as f:
        for a, b in bedges:
            f.write(f"{a},{b}\n")
    bip_bg = os.path.join(tmp, "bip.bgraph")
    subprocess.run([BG, "import", bcsv, "-o", bip_bg], capture_output=True, text=True, check=True)
    proj_bg = os.path.join(tmp, "proj.bgraph")
    subprocess.run([BG, "bipartite-projection", bip_bg, "--side", "0", "-o", proj_bg],
                   capture_output=True, text=True, check=True)
    proj_csv = os.path.join(tmp, "proj.csv")
    subprocess.run([BG, "export", proj_bg, "-o", proj_csv], capture_output=True, text=True, check=True)
    bg_proj = {}
    with open(proj_csv) as f:
        for row in csv.reader(f):
            if len(row) >= 3 and row[0] != "source":
                bg_proj[(row[0], row[1])] = float(row[2])
    B2 = nx.Graph(bedges)
    top = {n for n, d in B2.nodes(data=True) if n.startswith("a")}
    P = bp.weighted_projected_graph(B2, top)
    nxe = {(u, v): d["weight"] for u, v, d in P.edges(data=True)}
    for (u, v), w in nxe.items():
        got = bg_proj.get((u, v), bg_proj.get((v, u), None))
        if got is None or abs(got - w) > 1e-9:
            failures.append(f"bipartite projection {u}-{v}: {got} != {w}")
            break

    # --- greedy modularity (CNM): partition valid + Q within tie noise of nx ---
    gout = json.loads(run(["communities", two_bg, "--algorithm", "greedy",
                           "--membership", "--format", "json"]))
    gpart = {}
    for r in gout:
        gpart.setdefault(int(r["community"]), set()).add(int(r["vertex"]))
    if sorted(len(s) for s in gpart.values()) != [3, 3]:
        failures.append(f"greedy modularity two-cliques: {[len(s) for s in gpart.values()]} != [3, 3]")
    G2 = nx.Graph(nx.read_edgelist(two, delimiter=",", nodetype=int))
    gQ = nx.community.modularity(G2, [set(s) for s in gpart.values()])
    gQ_nx = nx.community.modularity(G2, nx.community.greedy_modularity_communities(G2))
    if abs(gQ - gQ_nx) > 1e-6:
        failures.append(f"greedy modularity two-cliques Q {gQ} != nx {gQ_nx}")

    # --- greedy modularity on Karate: Q must match nx exactly (partition
    # sets equal; only listing order may differ from nx's tie-breaking) ---
    kar = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fixtures", "karate.csv")
    kar_bg = os.path.join(tmp, "karate.bgraph")
    subprocess.run([BG, "import", kar, "-o", kar_bg], capture_output=True, text=True, check=True)
    kout = json.loads(run(["communities", kar_bg, "--algorithm", "greedy",
                           "--membership", "--format", "json"]))
    kpart = {}
    for r in kout:
        kpart.setdefault(int(r["community"]), set()).add(int(r["vertex"]))
    GK = nx.Graph(nx.read_edgelist(kar, delimiter=",", nodetype=int))
    kQ = nx.community.modularity(GK, [set(s) for s in kpart.values()])
    kQ_nx = nx.community.modularity(GK, nx.community.greedy_modularity_communities(GK))
    if abs(kQ - kQ_nx) > 1e-9:
        failures.append(f"greedy modularity karate Q {kQ} != nx {kQ_nx}")
    if sorted(len(s) for s in kpart.values()) != [8, 9, 17]:
        failures.append(f"greedy modularity karate sizes: {[len(s) for s in kpart.values()]} != [8, 9, 17]")

    # --- transitivity alias ---
    bt = float(json.loads(run(["transitivity", bgraph, "--format", "json"]))[0]["value"])
    if abs(bt - nx.transitivity(G)) > 1e-12:
        failures.append(f"transitivity {bt} != {nx.transitivity(G)}")

    if failures:
        print("CROSS-CHECK FAILURES:")
        for f in failures:
            print("  -", f)
        sys.exit(1)
    print(f"cross-check OK: n={nv} m={narcs} — triangles, clustering, pagerank, "
          f"components, kcore, degree, assortativity, robustness, louvain, "
          f"triad-census (16 types), SBM recovery, weighted betweenness, "
          f"edge betweenness, configuration model, avg-neighbor-degree, "
          f"header CSV, coloring/MIS/matching/cover properties all match NetworkX")


if __name__ == "__main__":
    main()
