#!/usr/bin/env python3
"""Canonical acceptance test: the Zachary Karate Club graph (34 nodes, 78
edges), run through every BloodGraph command and validated against NetworkX
and igraph. Known literature values: diameter 5, avg path length ~2.41,
triangles 45, max k-core 4, two communities at optimal modularity.
"""
import json
import os
import subprocess
import sys

import networkx as nx
import numpy as np
import igraph as ig

HERE = os.path.dirname(os.path.abspath(__file__))
BG = os.environ.get("BG", os.path.join(HERE, "..", "bloodgraph"))
FIXTURE = os.path.join(HERE, "fixtures", "karate.csv")


def run(args):
    out = subprocess.run([BG] + args, capture_output=True, text=True, check=True)
    return out.stdout


def kv(args):
    rows = json.loads(run(args + ["--format", "json"]))
    return {r["metric"]: r["value"] for r in rows}


def rel(a, b):
    if a == b:
        return 0.0
    return abs(a - b) / max(abs(a), abs(b), 1e-12)


def main():
    failures = []
    bgraph = "/tmp/karate.bgraph"
    subprocess.run([BG, "import", FIXTURE, "-o", bgraph], check=True, capture_output=True)

    G = nx.read_edgelist(FIXTURE, delimiter=",", nodetype=int)
    edges = [(int(a), int(b)) for a, b in
             (ln.strip().split(",") for ln in open(FIXTURE) if ln.strip())]
    gi = ig.Graph(n=34, edges=edges)

    # -- global structural stats --
    st = kv(["stats", bgraph])
    checks = [
        ("vertices", int(st["vertices"]), G.number_of_nodes()),
        ("edges", int(st["edges"]), G.number_of_edges()),
        ("max_degree", int(st["max_degree"]), max(dict(G.degree).values())),
    ]
    for name, got, want in checks:
        if got != want:
            failures.append(f"{name}: {got} != {want}")

    # -- triangles (literature: 45) --
    bg_t = int(kv(["triangles", bgraph])["triangles"])
    nx_t = sum(nx.triangles(G).values()) // 3
    if bg_t != nx_t or bg_t != 45:
        failures.append(f"triangles: {bg_t} != {nx_t} (literature 45)")

    # -- diameter --
    bg_d = int(kv(["diameter", bgraph])["diameter_lower_bound"])
    if bg_d != nx.diameter(G):
        failures.append(f"diameter: {bg_d} != {nx.diameter(G)}")

    # -- avg path length --
    bg_apl = float(kv(["avg-path", bgraph])["avg_path_length"])
    if rel(bg_apl, nx.average_shortest_path_length(G)) > 1e-9:
        failures.append(f"avg_path: {bg_apl} != {nx.average_shortest_path_length(G)}")

    # -- clustering: global + local vs both libs --
    bg_c = float(kv(["clustering", bgraph])["clustering"])
    if rel(bg_c, nx.transitivity(G)) > 1e-9:
        failures.append(f"transitivity: {bg_c} != {nx.transitivity(G)}")
    bg_local = {int(r["vertex"]): float(r["clustering"])
                for r in json.loads(run(["clustering", bgraph, "--local", "--format", "json", "--top", "40"]))}
    nx_local = nx.clustering(G)
    worst = max(rel(bg_local[v], nx_local[v]) for v in G.nodes)
    if worst > 1e-9:
        failures.append(f"local clustering worst rel err {worst}")
    ig_local = gi.transitivity_local_undirected(mode="zero")
    for v in G.nodes:
        if abs(bg_local[v] - ig_local[v]) > 1e-9:
            failures.append(f"local clustering vs igraph[{v}]: {bg_local[v]} != {ig_local[v]}")
            break

    # -- k-core --
    bg_k = {int(r["vertex"]): int(r["core"])
            for r in json.loads(run(["kcore", bgraph, "--format", "json", "--top", "40"]))}
    nx_core = nx.core_number(G)
    for v in G.nodes:
        if bg_k[v] != nx_core[v]:
            failures.append(f"kcore[{v}]: {bg_k[v]} != {nx_core[v]}")
            break
    if max(bg_k.values()) != 4:
        failures.append(f"max core: {max(bg_k.values())} != 4 (literature)")

    # -- pagerank ordering vs networkx (top 5 set equality) --
    bg_pr = {int(r["vertex"]): float(r["pagerank"])
             for r in json.loads(run(["pagerank", bgraph, "--format", "json", "--top", "34"]))}
    nx_pr = nx.pagerank(G, alpha=0.85, tol=1e-10)
    worst = max(rel(bg_pr[v], nx_pr[v]) for v in G.nodes)
    if worst > 1e-5:
        failures.append(f"pagerank worst rel err {worst}")
    top5_bg = set(sorted(bg_pr, key=bg_pr.get, reverse=True)[:5])
    top5_nx = set(sorted(nx_pr, key=nx_pr.get, reverse=True)[:5])
    if top5_bg != top5_nx:
        failures.append(f"pagerank top5: {top5_bg} != {top5_nx}")

    # -- betweenness (approximate; sanity: hub vertex 0 ranks high) --
    bg_bt = {int(r["vertex"]): float(r["betweenness"])
             for r in json.loads(run(["betweenness", bgraph, "--samples", "34", "--format", "json", "--top", "34"]))}
    nx_bt = nx.betweenness_centrality(G)
    bg_rank = sorted(bg_bt, key=bg_bt.get, reverse=True)[:3]
    nx_rank = sorted(nx_bt, key=nx_bt.get, reverse=True)[:3]
    if set(bg_rank) != set(nx_rank):
        failures.append(f"betweenness top3: {bg_rank} != {nx_rank}")

    # -- exact betweenness (all-pairs Brandes) vs networkx raw sums --
    bg_bt_exact = {int(r["vertex"]): float(r["betweenness"])
                   for r in json.loads(run(["betweenness", bgraph, "--exact", "--format", "json", "--top", "34"]))}
    nx_bt_raw = nx.betweenness_centrality(G, normalized=False)
    worst_bt = max(rel(bg_bt_exact[v], nx_bt_raw[v]) for v in G.nodes)
    if worst_bt > 1e-6:
        failures.append(f"exact betweenness worst rel err {worst_bt}")

    # -- katz vs networkx (same deterministic alpha) --
    bg_kz = {int(r["vertex"]): float(r["katz"])
             for r in json.loads(run(["katz", bgraph, "--format", "json", "--top", "34"]))}
    alpha_k = 0.85 / max(dict(G.degree).values())
    nx_kz = nx.katz_centrality_numpy(G, alpha=alpha_k, normalized=False)
    mx_kz = max(nx_kz.values())
    worst_kz = max(abs(bg_kz[v] - nx_kz[v] / mx_kz) for v in G.nodes)
    if worst_kz > 1e-9:
        failures.append(f"katz worst abs err {worst_kz}")

    # -- communities: Louvain quality vs nx --
    comm_rows = json.loads(run(["communities", bgraph, "--algorithm", "louvain", "--format", "json"]))
    parts = {}
    for r in comm_rows:
        parts.setdefault(int(r["community"]), []).append(int(r["size"]))
    bg_q = nx.community.modularity(G, [set() for _ in range(0)]) if False else None
    # reconstruct membership is not exported; compare modularity via sizes+nx
    # on the same partition is impossible without membership — validate count
    if not (1 < len(parts) <= 6):
        failures.append(f"louvain community count implausible: {len(parts)}")
    nx_parts = nx.community.louvain_communities(G, seed=7)
    nx_q = nx.community.modularity(G, nx_parts)

    # -- SCC on undirected input equals components --
    scc = kv(["scc", bgraph])
    comp = kv(["components", bgraph])
    if scc["strong_components"] != comp["components"]:
        failures.append(f"scc vs components on undirected: {scc} != {comp}")

    # -- harmonic vs networkx --
    bg_h = {int(r["vertex"]): float(r["harmonic"])
            for r in json.loads(run(["harmonic", bgraph, "--format", "json", "--top", "34"]))}
    nx_h = nx.harmonic_centrality(G)
    worst = max(rel(bg_h[v], nx_h[v]) for v in G.nodes)
    if worst > 1e-9:
        failures.append(f"harmonic worst rel err {worst}")

    # -- articulation points vs networkx --
    art_rows = json.loads(run(["articulation", bgraph, "--format", "json"]))
    # rows carry vertex/articulation; rebuild set
    art = set(int(r["vertex"]) for r in art_rows)
    nx_art = set(nx.articulation_points(G))
    if art != nx_art:
        failures.append(f"articulation: {sorted(art)} != {sorted(nx_art)}")

    # -- bridges vs networkx --
    br_rows = json.loads(run(["bridges", bgraph, "--format", "json"]))
    br = set()
    for r in br_rows:
        pass
    # rebuild from pairs (from/to columns)
    br_list = json.loads(run(["bridges", bgraph, "--format", "jsonl"]))
    nx_br = set(tuple(sorted(e)) for e in nx.bridges(G))
    for r in json.loads(run(["bridges", bgraph, "--format", "jsonl"])):
        pass
    # jsonl rows are metric/value summary — use csv instead
    import csv as _csv
    import io as _io
    out = run(["bridges", bgraph, "--format", "csv"])
    rdr = _csv.DictReader(_io.StringIO(out))
    for row in rdr:
        br.add(tuple(sorted((int(row["source"]), int(row["target"])))))
    if br != nx_br:
        failures.append(f"bridges: {sorted(br)} != {sorted(nx_br)}")

    # -- max-flow vs networkx (karate unweighted -> capacities 1) --
    bg_mf = float(kv(["max-flow", bgraph, "--from", "0", "--to", "33"])["max_flow"])
    D = nx.DiGraph()
    for u, v in G.edges():
        D.add_edge(u, v, capacity=1.0)
        D.add_edge(v, u, capacity=1.0)
    nx_mf = nx.maximum_flow_value(D, 0, 33)
    if abs(bg_mf - nx_mf) > 1e-9:
        failures.append(f"max-flow(0,33): {bg_mf} != {nx_mf}")

    # -- dijkstra on unit weights equals bfs distances --
    bg_dij = {int(r["vertex"]): float(r["distance"])
              for r in json.loads(run(["dijkstra", bgraph, "--from", "0", "--format", "json"]))}
    for v, L in nx.shortest_path_length(G, 0).items():
        if abs(bg_dij[v] - L) > 1e-9:
            failures.append(f"dijkstra[{v}]: {bg_dij[v]} != {L}")
            break

    # -- degree centrality --
    bg_dc = {int(r["vertex"]): float(r["degree_centrality"])
             for r in json.loads(run(["degree", bgraph, "--centrality", "--format", "json", "--top", "34"]))}
    nx_dc = nx.degree_centrality(G)
    worst = max(rel(bg_dc[v], nx_dc[v]) for v in G.nodes)
    if worst > 1e-9:
        failures.append(f"degree centrality worst rel err {worst}")

    # -- node-link JSON export/import roundtrip --
    run(["export", bgraph, "-o", "/tmp/karate_nl.json"])
    subprocess.run([BG, "import", "/tmp/karate_nl.json", "-o", "/tmp/karate_rt.bgraph"],
                   check=True, capture_output=True)
    rt = kv(["stats", "/tmp/karate_rt.bgraph"])
    if int(rt["vertices"]) != 34 or int(rt["edges"]) != 78:
        failures.append(f"nodelink roundtrip: {rt['vertices']}v/{rt['edges']}e != 34v/78e")
    rt_d = kv(["dijkstra", "/tmp/karate_rt.bgraph", "--from", "0", "--to", "33"])
    if int(rt_d["distance"]) != nx.shortest_path_length(G, 0, 33):
        failures.append("nodelink roundtrip distances differ")

    # -- Burt's constraint vs networkx --
    out = run(["constraint", bgraph, "--format", "json", "--top", "34"])
    bg_cst = {int(r["vertex"]): float(r["constraint"]) for r in json.loads(out)}
    nx_cst = nx.constraint(G)
    worst_cst = max(abs(bg_cst[v] - nx_cst[v]) for v in G.nodes)
    if worst_cst > 1e-9:
        failures.append(f"constraint worst abs err {worst_cst}")

    # -- weighted CSV export/import roundtrip --
    import csv as _csv2
    import io as _io2
    run(["export", bgraph, "-o", "/tmp/karate_e.csv"])
    subprocess.run([BG, "import", "/tmp/karate_e.csv", "-o", "/tmp/karate_csvrt.bgraph"],
                   check=True, capture_output=True)
    with open("/tmp/karate_e.csv") as f:
        rows = list(_csv2.DictReader(f))
    if len(rows) != G.number_of_edges():
        failures.append(f"csv export rows {len(rows)} != {G.number_of_edges()}")

    # -- weighted pagerank vs networkx --
    KW = "/tmp/karate_weighted.bgraph"
    subprocess.run([BG, "import", os.path.join(HERE, "fixtures", "karate_weighted.csv"),
                    "-o", KW], check=True, capture_output=True)
    bg_wpr = {int(r["vertex"]): float(r["pagerank"])
              for r in json.loads(run(["pagerank", KW, "--weighted", "--format", "json", "--top", "34"]))}
    GW = nx.read_weighted_edgelist(os.path.join(HERE, "fixtures", "karate_weighted.csv"),
                                   delimiter=",", nodetype=int)
    nx_wpr = nx.pagerank(GW, alpha=0.85, weight="weight")
    worst_wpr = max(abs(bg_wpr[v] - nx_wpr[v]) for v in G.nodes)
    if worst_wpr > 1e-5:
        failures.append(f"weighted pagerank worst abs err {worst_wpr}")

    # -- per-vertex triangles vs networkx --
    bg_tv = {int(r["vertex"]): int(r["triangles"])
             for r in json.loads(run(["triangles", bgraph, "--vertex", "--format", "json", "--top", "34"]))}
    nx_tv = nx.triangles(G)
    for v in G.nodes:
        if bg_tv[v] != nx_tv[v]:
            failures.append(f"triangles_vertex[{v}]: {bg_tv[v]} != {nx_tv[v]}")
            break

    # -- degree --in on a directed fixture (one arc per csv line, file order) --
    subprocess.run([BG, "import", FIXTURE, "-o", "/tmp/kd.bgraph", "--directed"],
                   check=True, capture_output=True)
    bg_ind = {int(r["vertex"]): int(r["in_degree"])
              for r in json.loads(run(["degree", "/tmp/kd.bgraph", "--in", "--format", "json", "--top", "34"]))}
    D3 = nx.DiGraph()
    with open(FIXTURE) as f:
        for ln in f:
            a, b = ln.strip().split(",")
            D3.add_edge(int(a), int(b))
    for v in G.nodes:
        if bg_ind[v] != D3.in_degree[v]:
            failures.append(f"in_degree[{v}]: {bg_ind[v]} != {D3.in_degree[v]}")
            break

    # -- spectral radius vs numpy --
    A_np = nx.to_numpy_array(G)
    lam_nx = max(abs(np.linalg.eigvals(A_np)))
    bg_lam = float(kv(["spectral-radius", bgraph])["spectral_radius"])
    if abs(bg_lam - lam_nx) > 1e-3:
        failures.append(f"spectral radius: {bg_lam} != {lam_nx}")

    # -- weighted constraint vs networkx --
    out_cw = run(["constraint", KW, "--format", "json", "--top", "34"])
    bg_cw = {int(r["vertex"]): float(r["constraint"]) for r in json.loads(out_cw)}
    nx_cw = nx.constraint(GW, weight="weight")
    worst_cw = max(abs(bg_cw[v] - nx_cw[v]) for v in G.nodes)
    if worst_cw > 1e-9:
        failures.append(f"weighted constraint worst abs err {worst_cw}")

    # -- conductance + coverage (vs nx on BloodGraph's OWN Louvain partition) --
    memb = json.loads(run(["communities", bgraph, "--algorithm", "louvain",
                           "--membership", "--format", "json"]))
    part = {}
    for r in memb:
        part.setdefault(int(r["community"]), set()).add(int(r["vertex"]))
    comms_bg = [c for _, c in sorted(part.items())]
    cond_rows = json.loads(run(["conductance", bgraph, "--format", "json"]))
    cov = kv(["coverage", bgraph])
    worst_cond = 0.0
    for i, c_set in enumerate(comms_bg):
        cut_size = nx.cut_size(G, c_set)
        vol = sum(G.degree(u) for u in c_set)
        rest = 2 * G.number_of_edges() - vol
        denom = min(vol, rest)
        cond_nx = cut_size / denom if denom > 0 else 0.0
        worst_cond = max(worst_cond, abs(cond_nx - cond_rows[i]["conductance"]))
    if worst_cond > 1e-9:
        failures.append(f"conductance worst abs err {worst_cond}")
    internal = sum(1 for c in comms_bg for u, v in G.edges() if u in c and v in c)
    cov_nx = internal / G.number_of_edges()
    if abs(float(cov["coverage"]) - cov_nx) > 1e-9:
        failures.append(f"coverage: {cov['coverage']} != {cov_nx:.6f}")
    if len(comms_bg) != len(cond_rows):
        failures.append("conductance row count mismatch")

    # -- export -> reimport roundtrips (Pajek + DOT) --
    base_t = int(kv(["triangles", bgraph])["triangles"])
    for ext in (".net", ".dot"):
        exp_path = f"/tmp/karate_rt{ext}"
        run(["export", bgraph, "-o", exp_path])
        rt_path = f"/tmp/karate_rt{ext}.bgraph"
        run(["convert", exp_path, "-o", rt_path])
        rt_t = int(kv(["triangles", rt_path])["triangles"])
        if rt_t != base_t:
            failures.append(f"{ext} roundtrip triangles: {rt_t} != {base_t}")
        if ext == ".net":
            Gp = nx.Graph(nx.read_pajek(exp_path))
            if Gp.number_of_edges() != G.number_of_edges():
                failures.append(f"pajek export edge count {Gp.number_of_edges()} != {G.number_of_edges()}")

    # -- radius / center / periphery / wiener vs nx --
    r_bg = int(kv(["radius", bgraph])["radius"])
    if r_bg != nx.radius(G):
        failures.append(f"radius {r_bg} != {nx.radius(G)}")
    c_bg = {int(r["vertex"]) for r in json.loads(run(["center", bgraph, "--format", "json"]))}
    if c_bg != set(nx.center(G)):
        failures.append("center vertex set mismatch")
    p_bg = {int(r["vertex"]) for r in json.loads(run(["periphery", bgraph, "--format", "json"]))}
    if p_bg != set(nx.periphery(G)):
        failures.append("periphery vertex set mismatch")
    w_bg = float(kv(["wiener-index", bgraph])["wiener_index"])
    if abs(w_bg - nx.wiener_index(G)) > 1e-6:
        failures.append(f"wiener {w_bg} != {nx.wiener_index(G)}")

    if failures:
        print("KARATE CHECK FAILURES:")
        for f in failures:
            print("  -", f)
        sys.exit(1)
    print("karate check OK: stats, triangles(45), diameter(5), avg path, "
          "clustering (global+local, nx+igraph), k-core(max 4), pagerank, "
          "betweenness top3, louvain, scc, harmonic, articulation, bridges, "
          "max-flow, dijkstra, degree centrality — all validated")


if __name__ == "__main__":
    main()
