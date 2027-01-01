#!/usr/bin/env python3
"""Differential test: every bloodgraph command that computes something, against
independent references (NetworkX, igraph, or the definition written out here).

Runs on many small graphs chosen to be awkward: disconnected, isolated vertices,
trees, dense, bipartite, stars, directed with sinks and cycles, weighted.
Prints one line per command and exits non-zero on any mismatch.

    python3 bench/verify.py [--graphs 60] [--only pagerank,mst] [--seed 1]
"""
from fractions import Fraction
import argparse, collections, itertools, json, math, multiprocessing, os, random, shutil, subprocess, sys, tempfile, warnings

import igraph as ig
import networkx as nx
import numpy as np
from scipy.optimize import minimize_scalar
from scipy.special import zeta

warnings.filterwarnings("ignore")
BG = os.environ.get("BG", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "bloodgraph"))
TMP = tempfile.mkdtemp(prefix="bgverify-")
CHECKS = []


class Mismatch(Exception):
    pass


class Case:
    """One graph: bloodgraph file, NetworkX graph and igraph graph on vertices 0..n-1."""

    def __init__(self, name, n, edges, directed=False, weighted=False):
        self.name, self.n, self.directed, self.weighted = name, n, directed, weighted
        self.edges = edges
        self.G = (nx.DiGraph if directed else nx.Graph)()
        self.G.add_nodes_from(range(n))
        for e in edges:
            self.G.add_edge(e[0], e[1], weight=e[2] if weighted else 1.0)
        self.I = ig.Graph(n=n, edges=[e[:2] for e in edges], directed=directed)
        self.W = [e[2] for e in edges] if weighted else None
        self.path = os.path.join(TMP, name.replace("/", "_") + ".bgraph")

    def store(self, folder):
        self.path = os.path.join(folder, os.path.basename(self.path))
        write_store(self.path, self.G, self.directed, self.weighted)

    def raw(self, *args):
        p = subprocess.run([BG, args[0], self.path, *map(str, args[1:]), "--format", "json"], capture_output=True, text=True)
        if p.returncode:
            raise Mismatch(f"exit {p.returncode}: {(p.stderr or p.stdout).strip().splitlines()[:1]}")
        return json.loads(p.stdout) if p.stdout.strip() else []

    def kv(self, *args):
        return {r["metric"]: r["value"] for r in self.raw(*args)}

    def one(self, *args):
        return next(iter(self.kv(*args).values()))

    def col(self, field, *args):
        rows = self.raw(*args)
        got = {int(r["vertex"]): float(r[field]) for r in rows}
        if len(got) != len(rows):
            raise Mismatch("a vertex is listed twice")
        return got


def write_store(path, G, directed, weighted):
    """The documented .bgraph layout, written here so the importer is not trusted."""
    n = G.number_of_nodes()
    adj = [sorted(G.adj[v].items()) for v in range(n)]
    m = sum(map(len, adj))
    with open(path, "wb") as f:
        f.write(b"BGRAPH01" + n.to_bytes(8, "little") + m.to_bytes(8, "little"))
        f.write(bytes([int(directed) | (4 if weighted else 0)]) + b"\0" * 7)
        off = np.cumsum([0] + [len(a) for a in adj]).astype("<u8")
        f.write(off.tobytes())
        f.write(np.array([w for a in adj for w, _ in a], dtype="<u4").tobytes())
        if weighted:
            text = " ".join(repr(float(d["weight"])) for a in adj for _, d in a).encode()
            f.write(len(text).to_bytes(8, "little") + text)


def same(got, want, tol=1e-9, what=""):
    got, want = float(got), float(want)
    if math.isnan(got) and math.isnan(want):
        return
    if math.isinf(got) and got == want:
        return
    if not abs(got - want) <= tol * max(1.0, abs(want)):
        raise Mismatch(f"{what} got {got:.12g}, expected {want:.12g}")


def same_map(got, want, tol=1e-9, what="vertex"):
    if set(got) != set(want):
        raise Mismatch(f"{what} set differs: missing {sorted(set(want) - set(got))[:5]}, extra {sorted(set(got) - set(want))[:5]}")
    for k in want:
        same(got[k], want[k], tol, f"{what} {k}:")


def check(name, kinds="udw", when=None):
    """kinds: u undirected, d directed, w weighted undirected, x weighted directed."""
    def deco(fn):
        CHECKS.append((name, kinds, when or (lambda c: True), fn))
        return fn
    return deco


connected = lambda c: c.n > 1 and (nx.is_strongly_connected if c.directed else nx.is_connected)(c.G)
has_edges = lambda c: c.G.number_of_edges() > 0
as_map = lambda seq: {i: x for i, x in enumerate(seq)}


def both(got, first, second, tol=1e-9):
    """The two references must agree with each other before bloodgraph is judged."""
    same_map(second, first, 1e-7, "references disagree at")
    same_map(got, first, tol)


# ---------------------------------------------------------------- basics
@check("info", "udwx")
def _(c):
    k = c.kv("info")
    same(k["vertices"], c.n, what="vertices")
    same(k["arcs"], sum(len(c.G.adj[v]) for v in c.G), what="arcs")


@check("stats", "ud")
def _(c):
    k = c.kv("stats")
    deg = [len(c.G.adj[v]) for v in c.G]
    same(k["vertices"], c.n)
    same(k["arcs" if c.directed else "edges"], c.G.number_of_edges(), what="edges")
    same(k["mean_degree"], np.mean(deg), what="mean_degree")
    same(k["max_degree"], max(deg), what="max")
    same(k["min_degree"], min(deg), what="min")
    same(k["isolated"], nx.number_of_isolates(c.G), what="isolated")
    same(k["density"], nx.density(c.G), what="density")


@check("degree", "ud")
def _(c):
    same_map(c.col("degree", "degree", "--top", c.n), {v: len(c.G.adj[v]) for v in c.G})


@check("degree --in", "d")
def _(c):
    same_map(c.col("in_degree", "degree", "--in", "--top", c.n), dict(c.G.in_degree()))


@check("degree --centrality", "u", lambda c: c.n > 1)
def _(c):
    same_map(c.col("degree_centrality", "degree", "--centrality", "--top", c.n), nx.degree_centrality(c.G))


@check("strength", "udwx")
def _(c):
    d = c.G.out_degree(weight="weight") if c.directed else c.G.degree(weight="weight")
    same_map(c.col("strength", "strength", "--top", c.n), dict(d))


@check("edges", "udwx")
def _(c):
    norm = (lambda a, b: (a, b)) if c.directed else (lambda a, b: (min(a, b), max(a, b)))
    rows = c.raw("edges")
    got = sorted(norm(int(r["source"]), int(r["target"])) for r in rows)
    if got != sorted(norm(a, b) for a, b in c.G.edges()):
        raise Mismatch(f"lists {len(got)} edges, expected {c.G.number_of_edges()}")
    if c.weighted:
        for r in c.raw("edges", "--weighted"):
            if "weight" not in r:
                raise Mismatch("--weighted shows no weight")
            same(r["weight"], c.G[int(r["source"])][int(r["target"])]["weight"], what="weight")


@check("neighbors", "ud")
def _(c):
    v = c.n // 2
    if [int(r["neighbor"]) for r in c.raw("neighbors", "--from", v)] != sorted(c.G.adj[v]):
        raise Mismatch("adjacency differs")


@check("degree-distribution", "ud")
def _(c):
    got = {int(r["degree"]): int(r["count"]) for r in c.raw("degree-distribution")}
    same_map(got, collections.Counter(len(c.G.adj[v]) for v in c.G))


@check("density", "ud", lambda c: c.n > 1)
def _(c):
    same(c.one("density"), nx.density(c.G))


# ------------------------------------------------------------ centrality
def solve_pagerank(c, weight):
    A = nx.to_numpy_array(c.G, nodelist=range(c.n), weight=weight)
    out = A.sum(1)
    P = np.where(out[:, None] > 0, A / np.where(out > 0, out, 1)[:, None], 1 / c.n)
    return as_map(np.linalg.solve(np.eye(c.n) - 0.85 * P.T, np.full(c.n, 0.15 / c.n)))


@check("pagerank", "ud")
def _(c):
    for t in (1, 4):
        got = c.col("pagerank", "pagerank", "--top", c.n, "--threads", t)
        both(got, solve_pagerank(c, None), as_map(c.I.pagerank(damping=0.85)), 1e-7)


@check("pagerank --weighted", "wx")
def _(c):
    got = c.col("pagerank", "pagerank", "--weighted", "--top", c.n)
    both(got, solve_pagerank(c, "weight"), as_map(c.I.pagerank(damping=0.85, weights=c.W)), 1e-7)


@check("pagerank --from", "udwx")
def _(c):
    weight = "weight" if c.weighted else None
    chosen = [v * 7919 % c.n for v in range(3)]
    for shares in (None, [2.5, 0, 1e-3]):
        start = {}
        for v, x in zip(chosen, shares or [1, 1, 1]):
            start[v] = start.get(v, 0) + x
        flags = ["--from", ",".join(map(str, chosen))] + (["--from-weights", ",".join(map(str, shares))] if shares else [])
        want = nx.pagerank(c.G, personalization=start, weight=weight, tol=1e-12 / c.n, max_iter=10000)
        for t in (1, 4):
            got = c.col("pagerank", "pagerank", *flags, *(["--weighted"] if weight else []), "--threads", t)
            same_map(got, want, 1e-7)
            if abs(sum(got.values()) - 1) > 1e-9:
                raise Mismatch("the scores do not add up to 1")


@check("betweenness --exact", "ud")
def _(c):
    for t in (1, 4):
        got = c.col("betweenness", "betweenness", "--exact", "--top", c.n, "--threads", t)
        # undirected bloodgraph scores follow NetworkX: each unordered pair counts once
        both(got, nx.betweenness_centrality(c.G, normalized=False), as_map(c.I.betweenness()), 1e-7)


@check("betweenness --weighted", "wx")
def _(c):
    got = c.col("weighted_betweenness", "betweenness", "--weighted", "--samples", 0, "--top", c.n)
    # exact fractions: with floats NetworkX misses ties such as 0.1 + 0.2 = 0.3
    H = c.G.copy()
    for _, _, d in H.edges(data=True):
        d["weight"] = Fraction(repr(d["weight"]))
    both(got, nx.betweenness_centrality(H, normalized=False, weight="weight"), as_map(c.I.betweenness(weights=c.W)), 1e-7)


@check("edge-betweenness", "ud", has_edges)
def _(c):
    for extra in ((), ("--samples", 0)):
        rows = c.raw("edge-betweenness", "--top", 10**6, *extra)
        key = (lambda a, b: (a, b)) if c.directed else (lambda a, b: (min(a, b), max(a, b)))
        got = {key(int(r["source"]), int(r["target"])): float(r["score"]) for r in rows}
        want = {key(*e): x for e, x in nx.edge_betweenness_centrality(c.G, normalized=False).items()}
        two = {key(*e.tuple): x for e, x in zip(c.I.es, c.I.edge_betweenness())}
        both(got, want, two, 1e-9)


@check("closeness", "ud")
def _(c):
    for t in (1, 4):
        same_map(c.col("closeness", "closeness", "--top", c.n, "--threads", t), nx.closeness_centrality(c.G))


@check("closeness-weighted", "wx")
def _(c):
    same_map(c.col("weighted_closeness", "closeness-weighted", "--top", c.n), nx.closeness_centrality(c.G, distance="weight"))


@check("harmonic", "ud")
def _(c):
    want = nx.harmonic_centrality(c.G)
    two = as_map(np.nan_to_num(c.I.harmonic_centrality(mode="in", normalized=False)))
    both(c.col("harmonic", "harmonic", "--top", c.n), want, two)


@check("harmonic --weighted", "wx")
def _(c):
    want = nx.harmonic_centrality(c.G, distance="weight")
    two = as_map(np.nan_to_num(c.I.harmonic_centrality(mode="in", weights=c.W, normalized=False)))
    both(c.col("harmonic", "harmonic", "--weighted", "--top", c.n), want, two)


def gap(M):
    """Ratio of the two largest eigenvalue magnitudes: near 1 the vector is ill-defined."""
    e = np.sort(np.abs(np.linalg.eigvals(M)))[::-1]
    return e[1] / e[0] if e[0] > 1e-9 else 1.0


@check("eigenvector", "ud", lambda c: connected(c))
def _(c):
    A = nx.to_numpy_array(c.G, nodelist=range(c.n), weight=None).T
    w, V = np.linalg.eig(A)
    x = np.abs(np.real(V[:, np.argmax(w.real)]))
    same_map(c.col("eigenvector", "eigenvector", "--top", c.n), as_map(x / x.max()), 1e-5)


def hits_reference(c):
    A = nx.to_numpy_array(c.G, nodelist=range(c.n), weight=None)
    if gap(A.T @ A) > 0.9:
        return None
    unit = lambda M: np.abs(np.linalg.eigh(M)[1][:, -1])
    return unit(A @ A.T), unit(A.T @ A)


@check("hits", "ud", has_edges)
def _(c):
    ref = hits_reference(c)
    if ref is None:
        return
    for field, x in zip(("hub", "authority"), ref):
        got = c.col(field, "hits", "--top", c.n)
        norm = math.sqrt(sum(v * v for v in got.values()))
        same_map({v: g / norm for v, g in got.items()}, as_map(x), 1e-5, field)


def katz_shape(c, field, *args, weight):
    """Katz solves x = alpha A^T x + beta. alpha is chosen by bloodgraph, so
    recover it from the scores and require one alpha to explain every vertex."""
    got = c.col(field, *args, "--top", c.n)
    A = nx.to_numpy_array(c.G, nodelist=range(c.n), weight=weight)
    x = np.array([got[v] for v in range(c.n)])
    M = np.column_stack([A.T @ x, np.ones(c.n)])
    (alpha, beta), *_ = np.linalg.lstsq(M, x, rcond=None)
    if np.linalg.matrix_rank(M) < 2:
        return
    worst = np.abs(M @ [alpha, beta] - x).max()
    lam = max(abs(np.linalg.eigvals(A)))
    if worst > 1e-5 * max(x.max(), 1e-12) or not 0 < alpha * max(lam, 1e-12) < 1 or beta <= 0:
        raise Mismatch(f"not a Katz solution: residual {worst:.2g}, alpha*lambda {alpha * lam:.3g}")


@check("katz", "ud", has_edges)
def _(c):
    katz_shape(c, "katz", "katz", weight=None)


@check("katz --weighted", "wx", has_edges)
def _(c):
    katz_shape(c, "weighted_katz", "katz", "--weighted", weight="weight")


@check("constraint", "u")
def _(c):
    same_map(c.col("constraint", "constraint", "--top", c.n), {v: (0.0 if math.isnan(x) else x) for v, x in nx.constraint(c.G).items()})


@check("constraint --weighted", "w")
def _(c):
    want = nx.constraint(c.G, weight="weight")
    same_map(c.col("constraint", "constraint", "--weighted", "--top", c.n), {v: (0.0 if math.isnan(x) else x) for v, x in want.items()})


@check("average-neighbor-degree", "ud")
def _(c):
    same_map(c.col("avg_neighbor_degree", "average-neighbor-degree", "--top", c.n), nx.average_neighbor_degree(c.G))


# ------------------------------------------------------------- structure
@check("components", "ud")
def _(c):
    comps = list(nx.weakly_connected_components(c.G) if c.directed else nx.connected_components(c.G))
    for t in (1, 4):
        k = c.kv("components", "--threads", t)
        same(k["components"], len(comps), what="count")
        same(k["largest"], max(map(len, comps)), what="largest")


@check("strongly-connected", "d")
def _(c):
    comps = list(nx.strongly_connected_components(c.G))
    k = c.kv("strongly-connected")
    same(k["strong_components"], len(comps), what="count")
    same(k["largest"], max(map(len, comps)), what="largest")


@check("has-cycle", "ud")
def _(c):
    want = not (nx.is_directed_acyclic_graph(c.G) if c.directed else nx.is_forest(c.G))
    if (c.one("has-cycle") == "yes") != want:
        raise Mismatch(f"expected {want}")


@check("triangles", "u")
def _(c):
    per = nx.triangles(c.G)
    for t in (1, 4):
        same(c.one("triangles", "--threads", t), sum(per.values()) // 3)
    same_map(c.col("triangles", "triangles", "--per-vertex", "--top", c.n), per)


@check("clustering", "u")
def _(c):
    for cmd in ("clustering", "transitivity"):
        for t in (1, 4):
            same(c.one(cmd, "--threads", t), nx.transitivity(c.G), what=cmd)
    same_map(c.col("clustering", "clustering", "--local", "--top", c.n), nx.clustering(c.G))


@check("clustering --weighted-clustering", "w")
def _(c):
    want = nx.clustering(c.G, weight="weight")
    for args in (("--weighted-clustering", "--local"), ("--local", "--weighted-clustering")):
        same_map(c.col("weighted_clustering", "clustering", *args, "--top", c.n), want)


@check("kcore", "ud")
def _(c):
    for t in (1, 4):
        both(c.col("core", "kcore", "--top", c.n, "--threads", t), nx.core_number(c.G), as_map(c.I.coreness()))


@check("ktruss", "u")
def _(c):
    simple = nx.Graph((a, b) for a, b in c.G.edges() if a != b)
    for t in (1, 4):
        rows = c.raw("ktruss", "--threads", t)
        got = {frozenset((int(r["source"]), int(r["target"]))): r["truss"] for r in rows}
        if len(got) != len(rows) or len(got) != simple.number_of_edges():
            raise Mismatch(f"{len(rows)} edges listed, expected {simple.number_of_edges()}")
        for k in range(2, max(got.values(), default=2) + 2):
            if {e for e, x in got.items() if x >= k} != set(map(frozenset, nx.k_truss(simple, k).edges())):
                raise Mismatch(f"{k}-truss differs")
    out = c.path + ".truss"
    subprocess.run([BG, "ktruss", c.path, "--k", "4", "-o", out], check=True, capture_output=True)
    n, a, _, names = load_all(out)
    want = nx.k_truss(simple, 4)
    if {(names[x], names[y]) for x, y in a} != {(str(x), str(y)) for e in want.edges() for x, y in (e, e[::-1])} or n != len(want):
        raise Mismatch("the saved 4-truss differs")


@check("assortativity", "ud", has_edges)
def _(c):
    a = c.I.assortativity_degree(directed=c.directed)
    if math.isnan(a) or abs(a) > 1 + 1e-9:
        return  # all degrees equal: undefined
    same(nx.degree_assortativity_coefficient(c.G), a, 1e-6, "references disagree:")
    same(c.one("assortativity"), a, 1e-6)


@check("one thread and many agree", "ud", has_edges)
def _(c):
    for field, *args in (("eigenvector", "eigenvector"), ("katz", "katz"), ("hub", "hits"), ("authority", "hits")):
        if args == ["eigenvector"] and not connected(c) or args == ["hits"] and hits_reference(c) is None:
            continue
        one, many = (c.col(field, *args, "--top", c.n, "--threads", t) for t in (1, 7))
        same_map(many, one, 1e-7, field)
    if not c.G.is_directed():
        same_map(c.col("triangles", "triangles", "--per-vertex", "--top", c.n, "--threads", 7), nx.triangles(c.G))
        same_map(c.col("clustering", "clustering", "--local", "--top", c.n, "--threads", 7), nx.clustering(c.G))
    else:
        same(c.one("reciprocity", "--threads", 7), nx.overall_reciprocity(c.G))


@check("bfs", "ud")
def _(c):
    for t in (1, 7):
        same_map(c.col("distance", "bfs", "--from", 0, "--threads", t), nx.single_source_shortest_path_length(c.G, 0))


@check("components --membership", "ud")
def _(c):
    parts = nx.weakly_connected_components(c.G) if c.G.is_directed() else nx.connected_components(c.G)
    same_map(c.col("component", "components", "--membership"), {v: min(p) for p in parts for v in p})


@check("reciprocity", "d", has_edges)
def _(c):
    both({0: c.one("reciprocity")}, {0: nx.overall_reciprocity(c.G)}, {0: c.I.reciprocity()})


@check("dyad-census", "d")
def _(c):
    k = c.kv("dyad-census")
    for key, want in zip(("mutual", "asymmetric", "null"), c.I.dyad_census()):
        same(k[key], want, what=key)


@check("triad-census", "d", lambda c: c.n >= 3)
def _(c):
    got = {str(r["triad"]).zfill(3): int(r["count"]) for r in c.raw("triad-census")}
    same_map(got, nx.triadic_census(c.G), what="triad")


@check("rich-club", "u", has_edges)
def _(c):
    got = {int(r["k"]): float(r["phi"]) for r in c.raw("rich-club")}
    same_map(got, nx.rich_club_coefficient(c.G, normalized=False), what="k")


@check("bipartite", "ud")
def _(c):
    U = c.G.to_undirected() if c.directed else c.G
    yes = nx.is_bipartite(U)
    if (c.one("bipartite") == "yes") != yes:
        raise Mismatch(f"expected {yes}")
    if yes:
        side = c.col("side", "bipartite", "--membership")
        if any(side[a] == side[b] for a, b in U.edges()):
            raise Mismatch("both ends of an edge on one side")


@check("bipartite-projection", "u", lambda c: nx.is_bipartite(c.G) and has_edges(c))
def _(c):
    side = c.col("side", "bipartite", "--membership")
    out = c.path + ".proj"
    p = subprocess.run([BG, "bipartite-projection", c.path, "--side", "0", "-o", out], capture_output=True, text=True)
    if p.returncode:
        raise Mismatch(p.stderr.strip()[:100])
    csv = out + ".csv"
    subprocess.run([BG, "export", out, "-o", csv], capture_output=True, check=True)
    keep = [v for v in c.G if side[v] == 0]
    P = nx.bipartite.weighted_projected_graph(c.G, keep)
    got = {}
    for line in open(csv).read().splitlines()[1:]:
        a, b, *w = line.split(",")
        got[tuple(sorted((int(a), int(b))))] = float(w[0])
    want = {tuple(sorted(e[:2])): e[2] for e in P.edges(data="weight")}
    same_map(got, want, what="pair")


# ------------------------------------------------------------- distances
def distances(c):
    return dict(nx.all_pairs_shortest_path_length(c.G))


@check("eccentricity radius diameter center periphery", "ud")
def _(c):
    # NetworkX refuses disconnected graphs; bloodgraph's rule there is "over
    # reachable vertices", checked against the definition
    ecc = {v: max(d.values()) for v, d in distances(c).items()}
    same_map(c.col("eccentricity", "eccentricity"), ecc)
    if connected(c):
        same_map(ecc, nx.eccentricity(c.G))
        lo, hi = nx.radius(c.G), nx.diameter(c.G)
        same(c.one("radius"), lo, what="radius")
        same(c.one("diameter", "--exact"), hi, what="diameter")
        for cmd, want in (("center", nx.center(c.G)), ("periphery", nx.periphery(c.G))):
            if sorted(int(r["vertex"]) for r in c.raw(cmd)) != sorted(want):
                raise Mismatch(f"{cmd} set differs")
    else:
        same(c.one("diameter", "--exact"), max(ecc.values()), what="diameter")


@check("diameter --approximate", "u", connected)
def _(c):
    d, got = nx.diameter(c.G), int(c.one("diameter", "--approximate"))
    if not (d + 1) // 2 <= got <= d:
        raise Mismatch(f"bound {got} outside [{(d + 1) // 2}, {d}]")


@check("wiener-index average-path-length", "ud", has_edges)
def _(c):
    s = [d for m in distances(c).values() for d in m.values() if d]
    if connected(c):
        same(c.one("wiener-index"), nx.wiener_index(c.G), what="wiener")
        same(c.one("average-path-length"), nx.average_shortest_path_length(c.G), what="mean")
    else:
        same(c.one("wiener-index"), sum(s) / (1 if c.directed else 2), what="wiener over reachable pairs")
    same(c.I.average_path_length(directed=c.directed), np.mean(s), what="references disagree")
    same(c.one("average-path-length"), np.mean(s), what="mean over reachable pairs")


@check("efficiency", "u", lambda c: c.n > 1)
def _(c):
    k = c.kv("efficiency")
    same(k["global_efficiency"], nx.global_efficiency(c.G), what="global")
    same(k["local_efficiency_mean"], nx.local_efficiency(c.G), what="local mean")
    want = {v: nx.global_efficiency(c.G.subgraph(c.G[v])) for v in c.G}
    same_map(c.col("local_efficiency", "efficiency-per-vertex", "--top", c.n), want)


@check("reachability", "ud")
def _(c):
    same_map(c.col("reachable", "reachability"), {v: len(d) - 1 for v, d in distances(c).items()})


@check("shortest-path", "ud")
def _(c):
    D = distances(c)
    for a, b in ((0, c.n - 1), (c.n // 2, 0), (0, 0)):
        got, want = c.one("shortest-path", "--from", a, "--to", b), D[a].get(b)
        if str(got) != ("unreachable" if want is None else str(want)):
            raise Mismatch(f"{a}->{b}: got {got}, expected {want}")
        if want is not None:
            path = [int(v) for v in str(c.kv("shortest-path", "--from", a, "--to", b)["path"]).split(" -> ")]
            if len(path) != want + 1 or (path[0], path[-1]) != (a, b) or not all(c.G.has_edge(*e) for e in zip(path, path[1:])):
                raise Mismatch(f"{a}->{b}: not a shortest path: {path}")


@check("named vertices", "ud", has_edges)
def _(c):
    """--from and --to take the names shown in the output, never positions."""
    text, g = c.path + ".named.csv", c.path + ".named.bgraph"
    name = lambda v: 1000 + 7 * (c.n - v)  # numbers that are not positions
    with open(text, "w") as f:
        f.writelines(f"{name(a)},{name(b)}\n" for a, b in c.G.edges())
    subprocess.run([BG, "import", text, "-o", g, "--compact"] + ["--directed"] * c.directed, check=True, capture_output=True)
    ref = nx.read_edgelist(text, delimiter=",", nodetype=int, create_using=nx.DiGraph if c.directed else nx.Graph)
    k = {x["metric"]: x["value"] for x in json.loads(subprocess.run([BG, "stats", g, "--format", "json"], capture_output=True, text=True).stdout)}
    same(k["vertices"], len(ref), what="vertices")
    same(k["density"], nx.density(ref), what="density")
    p = subprocess.run([BG, "import", text, "-o", g + "2"] + ["--directed"] * c.directed, capture_output=True, text=True)
    filled = max(ref) + 1 - len(ref)
    if load(g + "2")[0] != len(ref) and f"note: {filled} vertex numbers" not in p.stderr:
        raise Mismatch("import says nothing about filled-in vertices")
    D, seen = distances(c), sorted({v for e in c.G.edges() for v in e})
    for a, b in ((seen[0], seen[-1]), (seen[-1], seen[0])):
        q = [BG, "shortest-path", g, "--from", str(name(a)), "--to", str(name(b)), "--format", "json"]
        r = {x["metric"]: x["value"] for x in json.loads(subprocess.run(q, capture_output=True, text=True).stdout)}
        if str(r["length"]) != str(D[a].get(b, "unreachable")):
            raise Mismatch(f"{name(a)}->{name(b)}: got {r['length']}, expected {D[a].get(b)}")
    near = subprocess.run([BG, "neighbors", g, "--from", str(name(seen[0])), "--format", "json"], capture_output=True, text=True).stdout
    got = {next(int(x) for x in r.values()) for r in json.loads(near or "[]")}
    if got != {name(w) for w in c.G.adj[seen[0]]}:
        raise Mismatch(f"neighbors of {name(seen[0])}: {sorted(got)}")
    p = subprocess.run([BG, "neighbors", g, "--from", "3"], capture_output=True, text=True)
    if p.returncode != 2 or "no vertex 3" not in p.stderr:
        raise Mismatch("an unknown name is accepted")


@check("dijkstra", "udwx")
def _(c):
    for a in (0, c.n // 2):
        same_map(c.col("distance", "dijkstra", "--from", a), nx.single_source_dijkstra_path_length(c.G, a))


@check("mst", "uw")
def _(c):
    T = nx.minimum_spanning_tree(c.G)
    k = c.kv("mst")
    same(k["total_weight"], T.size("weight"), what="weight")
    same(k["tree_edges"], T.number_of_edges(), what="edges")


@check("max-flow", "udwx", lambda c: c.n > 1)
def _(c):
    for a, b in ((0, c.n - 1), (c.n - 1, c.n // 3)):
        if a == b:
            continue
        k = c.kv("max-flow", "--from", a, "--to", b)
        both({0: k["max_flow"]}, {0: nx.maximum_flow_value(c.G, a, b, capacity="weight")},
             {0: c.I.maxflow_value(a, b, capacity=c.W or [1.0] * c.I.ecount())})


@check("articulation", "u")
def _(c):
    if sorted(int(r["vertex"]) for r in c.raw("articulation")) != sorted(nx.articulation_points(c.G)):
        raise Mismatch("set differs")


@check("bridges", "u")
def _(c):
    e = lambda a, b: (min(a, b), max(a, b))
    if sorted(e(int(r["source"]), int(r["target"])) for r in c.raw("bridges")) != sorted(e(*x) for x in nx.bridges(c.G)):
        raise Mismatch("set differs")


# ------------------------------------------------- spectra and fits
@check("spectral-radius", "ud", has_edges)
def _(c):
    A = nx.to_numpy_array(c.G, nodelist=range(c.n), weight=None)
    same(c.one("spectral-radius"), max(abs(np.linalg.eigvals(A))), 1e-5)


@check("powerlaw-fit", "u", lambda c: c.G.number_of_edges() > 5)
def _(c):
    deg = np.array([d for _, d in c.G.degree() if d])

    def fit(lo):  # discrete maximum likelihood with SciPy's zeta and optimizer
        tail = deg[deg >= lo]
        nll = lambda s: len(tail) * math.log(zeta(s, lo)) + s * np.log(tail).sum()
        g = minimize_scalar(nll, bounds=(1.0001, 50), method="bounded", options={"xatol": 1e-10}).x
        return g, max(abs((tail >= d).mean() - zeta(g, d) / zeta(g, lo)) for d in range(lo, tail.max() + 2)), len(tail)

    def judge(k, lo):
        g, ks, n = fit(lo)
        same(k["n_tail"], n, what="n_tail")
        if g < 49:  # at the bound the likelihood has no maximum
            same(k["gamma"], g, 1e-4, "gamma")
            same(k["ks_stat"], ks, 1e-4, "ks_stat")
        return ks

    k = c.kv("powerlaw-fit")
    ks = judge(k, int(k["d_min"]))
    starts = np.unique(deg)
    best = min(fit(int(lo))[1] for lo in (starts[:-2] if len(starts) > 2 else starts[:1]))
    same(ks, best, 1e-4, "another tail start fits better:")
    lo = int(np.median(deg))
    if len(np.unique(deg[deg >= lo])) > 2:
        k = c.kv("powerlaw-fit", "--min-degree", lo)
        same(k["d_min"], lo, what="d_min")
        judge(k, lo)
        g = float(k["gamma"])
        if int(k["n_tail"]) < 50:  # igraph shrinks the exponent of small samples
            g = (g * (int(k["n_tail"]) - 1) + 1) / int(k["n_tail"])
        same(g, ig.power_law_fit(deg.tolist(), xmin=lo, method="discrete").alpha, 1e-3, "gamma, igraph")


@check("small-world", "u", lambda c: connected(c) and nx.transitivity(c.G) > 0 and c.G.number_of_edges() > c.n * 1.2)
def _(c):
    k = {a: float(b) for a, b in c.kv("small-world").items()}
    mean = 2 * c.G.number_of_edges() / c.n
    same(k["clustering"], nx.transitivity(c.G), what="clustering")
    same(k["path_length"], nx.average_shortest_path_length(c.G), what="path")
    same(k["clustering_ER"], mean / (c.n - 1), what="clustering_ER")
    same(k["path_ER"], math.log(c.n) / math.log(mean), what="path_ER")
    same(k["sigma"], (k["clustering"] / k["clustering_ER"]) / (k["path_length"] / k["path_ER"]), what="sigma")


# ----------------------------------------------------------- communities
def groups(c, *args):
    out = collections.defaultdict(set)
    for v, g in c.col("community", "communities", "--membership", *args).items():
        out[g].add(v)
    return out


@check("communities", "u", has_edges)
def _(c):
    best = max(nx.community.modularity(c.G, nx.community.louvain_communities(c.G, seed=s, weight=None)) for s in range(3))
    for algo in ("louvain", "greedy", "label-prop"):
        for t in (1, 4) if algo != "greedy" else (1,):
            g = groups(c, "--algorithm", algo, "--threads", t)
            q = nx.community.modularity(c.G, g.values(), weight=None)  # also checks it is a partition
            sizes = sorted(int(r["size"]) for r in c.raw("communities", "--algorithm", algo)) if t == 1 else None
            if sizes is not None and sizes != sorted(map(len, g.values())):
                raise Mismatch(f"{algo}: size table and membership differ")
            # the plain run is one attempt against nx's best of three seeds: its slack
            # carries that asymmetry, the --restarts 3 gate below is the strict one
            if algo == "louvain" and q < best - (0.08 if c.n > 15 else 0.1):
                raise Mismatch(f"louvain Q {q:.4f}, NetworkX {best:.4f}")
            if algo == "greedy":
                nq = nx.community.modularity(c.G, nx.community.greedy_modularity_communities(c.G), weight=None)
                if q < nq - 0.05:
                    raise Mismatch(f"greedy Q {q:.4f}, NetworkX {nq:.4f}")
            for part in g.values():
                if not nx.is_connected(c.G.subgraph(part)) and algo == "louvain":
                    raise Mismatch("louvain community is not connected")
    # with restarts the bar is high: three shuffles should match nx's best of three seeds
    g3 = groups(c, "--algorithm", "louvain", "--restarts", 3)
    q3 = nx.community.modularity(c.G, g3.values(), weight=None)
    if q3 < best - 0.02:
        raise Mismatch(f"louvain --restarts 3 Q {q3:.4f}, NetworkX {best:.4f}")


@check("modularity-score coverage conductance", "u", has_edges)
def _(c):
    g = groups(c, "--algorithm", "louvain")
    parts = [g[k] for k in sorted(g)]
    k = c.kv("modularity-score")
    same(k["modularity_q"], nx.community.modularity(c.G, parts, weight=None), what="Q")
    same(k["num_communities"], len(parts), what="count")
    same(c.one("coverage"), nx.community.partition_quality(c.G, parts)[0], what="coverage")
    rows = c.raw("modularity-score", "--per-community")
    if not rows or "q_contribution" not in rows[0]:
        raise Mismatch("--per-community prints no table")
    same(sum(float(r["q_contribution"]) for r in rows), k["modularity_q"], what="sum of contributions")
    for r in rows:
        same(r["internal_arcs"], c.G.subgraph(parts[int(r["community"])]).number_of_edges(), what="internal edges")
    cond = {int(r["community"]): float(r["conductance"]) for r in c.raw("conductance")}
    want = {}
    for i, s in enumerate(parts):
        # NetworkX divides by the smaller side's volume; undefined for empty sides
        vol, rest = nx.volume(c.G, s), nx.volume(c.G, set(c.G) - s)
        want[i] = nx.cut_size(c.G, s) / min(vol, rest) if min(vol, rest) else 0.0
    same_map(cond, want, what="community")


# ------------------------------------------------ links and robustness
@check("link-score", "u", lambda c: c.n > 2)
def _(c):
    rng = random.Random(c.n)
    for _ in range(4):
        a, b = rng.sample(range(c.n), 2)
        for cmd in ("link-score", "link-prediction"):
            k = c.kv(cmd, "--from", a, "--to", b)
            common = set(c.G[a]) & set(c.G[b])
            same(k["common_neighbors"], len(common), what="common")
            for key, fn in (("jaccard", nx.jaccard_coefficient), ("adamic_adar", nx.adamic_adar_index),
                            ("resource_allocation", nx.resource_allocation_index), ("preferential_attachment", nx.preferential_attachment)):
                same(k[key], next(iter(fn(c.G, [(a, b)])))[2], what=key)


@check("robustness", "ud")
def _(c):
    got = {int(r["removed_pct"]): float(r["lcc_fraction"]) for r in c.raw("robustness")}
    # directed: ranked by out-degree, pieces counted ignoring direction
    order = sorted(c.G, key=lambda v: (-len(c.G.adj[v]), v))
    pieces = nx.weakly_connected_components if c.directed else nx.connected_components
    want = {}
    for pct in range(10, 101, 10):
        H = c.G.subgraph(order[c.n * pct // 100:])
        want[pct] = max(map(len, pieces(H)), default=0) / c.n
    same_map(got, want, what="pct")


@check("robustness --strategy betweenness", "u")
def _(c):
    got = {int(r["removed_pct"]): float(r["lcc_fraction"]) for r in c.raw("robustness", "--strategy", "betweenness")}
    b = nx.betweenness_centrality(c.G, normalized=False)
    # equal scores may be broken either way, so only judge clear orders
    order = sorted(c.G, key=lambda v: (-round(b[v], 9), v))
    if len({round(x, 9) for x in b.values()}) < c.n:
        return
    for pct in range(10, 101, 10):
        H = c.G.subgraph(order[c.n * pct // 100:])
        same(got[pct], max(map(len, nx.connected_components(H)), default=0) / c.n, what=f"{pct}%")


@check("betweenness --samples", "ud", lambda c: c.n >= 6)
def _(c):
    k = c.n // 2
    got = c.col("betweenness", "betweenness", "--samples", k, "--top", c.n)
    # sources are evenly spaced and the sum is scaled up to all vertices
    src = [i * (c.n // k) for i in range(k)]
    part = nx.betweenness_centrality_subset(c.G, src, list(c.G), normalized=False)
    same_map(got, {v: x * c.n / k for v, x in part.items()}, 1e-7)


@check("coloring independent-set matching vertex-cover", "u")
def _(c):
    col = c.col("coloring", "coloring", "--membership")
    if any(col[a] == col[b] for a, b in c.G.edges()):
        raise Mismatch("improper coloring")
    same(c.one("coloring"), len(set(col.values())), what="colors")
    if len(set(col.values())) > max(dict(c.G.degree()).values()) + 1:
        raise Mismatch("more than max degree + 1 colors")
    s = {v for v, x in c.col("independent-set", "independent-set", "--membership").items() if x}
    if any(a in s and b in s for a, b in c.G.edges()) or any(v not in s and not set(c.G[v]) & s for v in c.G):
        raise Mismatch("not a maximal independent set")
    same(c.one("independent-set"), len(s), what="set size")
    mate = {int(r["vertex"]): r["matching"] for r in c.raw("matching", "--membership")}
    if c.raw("coloring", "--per-vertex") != c.raw("coloring", "--membership"):
        raise Mismatch("--per-vertex is ignored")
    M = {tuple(sorted((v, int(w)))) for v, w in mate.items() if str(w) != "-"}
    if not nx.is_maximal_matching(c.G, M):
        raise Mismatch("not a maximal matching")
    same(c.one("matching"), len(M), what="matching size")
    cover = {v for v, x in c.col("vertex-cover", "vertex-cover", "--membership").items() if x}
    if any(a not in cover and b not in cover for a, b in c.G.edges()):
        raise Mismatch("an edge is not covered")
    best = c.n - c.I.independence_number() if c.n <= 25 else None
    if best is not None and len(cover) > 2 * best:
        raise Mismatch(f"cover {len(cover)} is more than twice the optimum {best}")


@check("undirected-only commands refuse directed graphs", "d", has_edges)
def _(c):
    for cmd in ("triangles", "clustering", "transitivity", "constraint", "articulation", "bridges", "efficiency",
                "small-world", "mst", "rich-club", "bipartite-projection", "coloring", "independent-set", "matching", "vertex-cover",
                "communities", "modularity-score", "conductance", "coverage", "link-score"):
        more = {"link-score": ["--from", "0", "--to", "1"], "bipartite-projection": ["-o", c.path + ".out"]}.get(cmd, [])
        p = subprocess.run([BG, cmd, c.path, *more], capture_output=True, text=True)
        if p.returncode != 1 or "requires an undirected graph" not in p.stderr:
            raise Mismatch(f"{cmd} answered for a directed graph")


@check("run", "ud", has_edges)
def _(c):
    """A pipeline must print exactly what its commands print one by one."""
    cmds = ["pagerank", "kcore", "components", "degree", "closeness", "betweenness"] + ([] if c.directed else ["triangles", "clustering", "communities"])
    toml = c.path + ".toml"
    with open(toml, "w") as f:
        f.write(f'graph = "{c.path}"\nformat = "csv"\ntop = 7\nthreads = 1\nalgorithms = {json.dumps(cmds)}\n')
    one = "".join(subprocess.run([BG, x, c.path, "--top", "7", "--format", "csv"], capture_output=True, text=True).stdout for x in cmds)
    if subprocess.run([BG, "run", toml], capture_output=True, text=True).stdout != one:
        raise Mismatch("pipeline output differs from the single commands")


# -------------------------------------------- import, export, transforms
def load(path):
    raw = open(path, "rb").read()
    n, m = (int.from_bytes(raw[i:i + 8], "little") for i in (8, 16))
    off = np.frombuffer(raw, "<u8", n + 1, 32)
    tgt = np.frombuffer(raw, "<u4", m, 32 + 8 * (n + 1))
    return n, sorted((u, int(w)) for u in range(n) for w in tgt[off[u]:off[u + 1]])


def arcs(G):
    return sorted((a, b) for a in G for b in G.adj[a])


@check("import export", "udwx", has_edges)
def _(c):
    top = max(max(e) for e in c.G.edges())
    used = {v for e in c.G.edges() for v in e}
    flags = ["--directed"] if c.directed else []
    for sep in (" ", ",", "\t"):
        src, out = c.path + ".txt", c.path + ".again"
        rows = [e[:3] if c.weighted else e[:2] for e in c.edges]
        open(src, "w").write("\n".join(sep.join(map(str, r)) for r in rows) + "\n")
        for t in (1, 4):
            p = subprocess.run([BG, "import", src, "-o", out, "--threads", str(t), *flags, *(["--weights"] if c.weighted else [])], capture_output=True, text=True)
            if p.returncode:
                raise Mismatch(f"import failed: {p.stderr.strip()[:90]}")
            csv = out + ".csv"
            subprocess.run([BG, "export", out, "-o", csv], capture_output=True, check=True)
            lines = [l.split(",") for l in open(csv).read().splitlines()[1:]]
            norm = (lambda a, b: (a, b)) if c.directed else (lambda a, b: (min(a, b), max(a, b)))
            got = {norm(int(l[0]), int(l[1])): (float(l[2]) if c.weighted else 1.0) for l in lines}
            want = {norm(a, b): (w if c.weighted else 1.0) for a, b, w in c.G.edges(data="weight")}
            if len(lines) != len(want):
                raise Mismatch(f"round trip has {len(lines)} edges, expected {len(want)}")
            same_map(got, want, what="edge")


def read_dot(path):
    """Just the statements bloodgraph writes: one quoted node or edge per line."""
    text = open(path).read().splitlines()
    G = (nx.DiGraph if text[0].startswith("digraph") else nx.Graph)()
    for line in text[1:-1]:
        q = line.split('"')
        w = float(line.split("weight=")[1].split("]")[0]) if "weight=" in line else 1.0
        G.add_edge(q[1], q[3], weight=w) if len(q) > 3 else G.add_node(q[1])
    return G


def write_dot(G, path):
    d = G.is_directed()
    with open(path, "w") as f:
        f.write(("digraph" if d else "graph") + " g {\n  node [shape=box]; /* comment */\n")
        f.writelines(f"  {v};\n" for v in G)
        f.writelines(f"  {a} {'->' if d else '--'} {b} [weight={w}, color=red];\n" for a, b, w in G.edges(data="weight"))
        f.write("}\n")


def read_json(path):
    d = json.load(open(path))
    d.setdefault("links", d["edges"])  # the name NetworkX used before 3.6
    return nx.node_link_graph(d)


def write_json(G, path):
    json.dump(nx.node_link_data(G), open(path, "w"))  # integer ids, as NetworkX writes them


def simple(G):
    """Vertex names and weighted edges, whatever graph class a reader returned."""
    key = (lambda a, b: (a, b)) if G.is_directed() else (lambda a, b: (min(a, b), max(a, b)))
    return sorted(map(str, G)), {key(str(a), str(b)): float(1.0 if w is None else w) for a, b, w in G.edges(data="weight")}


FORMATS = {
    ".graphml": (nx.read_graphml, nx.write_graphml),
    ".net": (nx.read_pajek, lambda G, p: nx.write_pajek(nx.relabel_nodes(G, str), p)),
    ".dot": (read_dot, write_dot),
    ".json": (read_json, write_json),
}


@check("file formats", "udwx")
def _(c):
    want = simple(c.G)
    for ext, (read, write) in FORMATS.items():
        ours, theirs, back = c.path + ext, c.path + ".nx" + ext, c.path + ".back"
        # bloodgraph writes, the reference reads
        subprocess.run([BG, "export", c.path, "-o", ours], capture_output=True, check=True)
        H = read(ours)
        if H.is_directed() != c.directed or simple(H) != want:
            raise Mismatch(f"export {ext} differs when read back by the reference")
        # the reference writes, bloodgraph reads (direction comes from the file)
        write(c.G, theirs)
        for src in (theirs, ours):
            for cmd in ("import", "convert"):
                p = subprocess.run([BG, cmd, src, "-o", back], capture_output=True, text=True)
                if p.returncode:
                    raise Mismatch(f"{cmd} {ext}: {p.stderr.strip()[:80]}")
                n, a, w, names = load_all(back)
                name = lambda v: names[v] if names else str(v)
                key = (lambda x, y: (x, y)) if c.directed else (lambda x, y: (min(x, y), max(x, y)))
                got = sorted(map(name, range(n))), {key(name(x), name(y)): z for (x, y), z in zip(a, w)}
                if got != want or len(a) != sum(len(c.G.adj[x]) for x in c.G):
                    raise Mismatch(f"{cmd} {ext} written by {'the reference' if src == theirs else 'bloodgraph'} differs")


def load_all(path):
    raw = open(path, "rb").read()
    n, m = (int.from_bytes(raw[i:i + 8], "little") for i in (8, 16))
    off = np.frombuffer(raw, "<u8", n + 1, 32)
    at = 32 + 8 * (n + 1)
    tgt = np.frombuffer(raw, "<u4", m, at)
    at += 4 * m
    num = lambda i: int.from_bytes(raw[i:i + 8], "little")
    w = [1.0] * m
    if raw[24] & 8:
        w = np.frombuffer(raw, "<f8", m, at).tolist()
        at += 8 * m
    if raw[24] & 4:
        w = [float(x) for x in raw[at + 8:at + 8 + num(at)].split()]
        at += 8 + num(at)
    names = []
    if raw[24] & 2:
        count, at = num(at), at + 8
        for _ in range(count):
            names.append(raw[at + 8:at + 8 + num(at)].decode())
            at += 8 + num(at)
    return n, [(u, int(x)) for u in range(n) for x in tgt[off[u]:off[u + 1]]], w, names


@check("filter", "ud")
def _(c):
    out = c.path + ".f"
    keep = [v for v in c.G if len(c.G.adj[v]) >= 2]
    subprocess.run([BG, "filter", c.path, "--min-degree", "2", "-o", out], capture_output=True, check=True)
    n, a = load(out)
    H = nx.convert_node_labels_to_integers(c.G.subgraph(keep), ordering="sorted")
    if n != len(keep) or a != arcs(H):
        raise Mismatch("not the induced subgraph")


@check("sample", "ud")
def _(c):
    out, k = c.path + ".s", max(1, c.n // 2)
    subprocess.run([BG, "sample", c.path, "--vertices", str(k), "--seed", "3", "-o", out], capture_output=True, check=True)
    n, a, _, names = load_all(out)
    if n != k:
        raise Mismatch(f"{n} vertices, expected {k}")
    if names:
        ids = [int(x) for x in names]
        if len(set(ids)) != k or sorted((ids[x], ids[y]) for x, y in a) != sorted((x, y) for x, y in arcs(c.G) if x in set(ids) and y in set(ids)):
            raise Mismatch("not the induced subgraph")


@check("analyze report", "ud")
def _(c):
    p = subprocess.run([BG, "analyze", c.path, "--algorithms", "degree,pagerank,kcore,components" + ("" if c.directed else ",triangles,clustering")], capture_output=True, text=True)
    r = subprocess.run([BG, "report", c.path], capture_output=True, text=True)
    if p.returncode or r.returncode:
        raise Mismatch((p.stderr + r.stderr).strip()[:100])
    comps = list((nx.weakly_connected_components if c.directed else nx.connected_components)(c.G))
    core = max(nx.core_number(c.G).values(), default=0)
    line = dict(l.split(": ", 1) for l in p.stderr.splitlines() if ": " in l)
    same(line["analyze degree"].split("=")[1], np.mean([len(c.G.adj[v]) for v in c.G]), what="mean degree")
    same(line["analyze pagerank"].split("=")[1], max(solve_pagerank(c, None).values()), 1e-6, "max pagerank")
    same(line["analyze kcore"].split("=")[1], core, what="max core")
    if line["analyze components"] != f"count={len(comps)} largest={max(map(len, comps))}":
        raise Mismatch("components: " + line["analyze components"])
    card = {q[1].strip(): q[2].strip() for q in (l.split("|") for l in r.stdout.splitlines()) if len(q) > 3}
    same(card["density"], nx.density(c.G), what="report density")
    same(card["edges"], c.G.number_of_edges(), what="report edges")
    same(card["isolated"], nx.number_of_isolates(c.G), what="report isolated")
    same(card["max k-core"], core, what="report core")
    if not c.directed:
        same(line["analyze triangles"], sum(nx.triangles(c.G).values()) // 3, what="triangles")
        same(line["analyze clustering"], nx.transitivity(c.G), what="clustering")
        same(card["triangles"], sum(nx.triangles(c.G).values()) // 3, what="report triangles")


# Self-loops and repeated edges, for the measures where the references agree on
# what they mean.
@check("self-loops", "u", lambda c: c.n > 3)
def _(c):
    d = Case.__new__(Case)
    d.__dict__.update(c.__dict__)
    d.G = c.G.copy()
    d.G.add_edges_from([(0, 0), (c.n - 1, c.n - 1)], weight=1.0)
    d.path = c.path + ".loops"
    write_store(d.path, d.G, False, False)
    d.I = ig.Graph(n=c.n, edges=list(d.G.edges()))
    same(d.kv("stats")["edges"], d.G.number_of_edges(), what="edges")
    same(d.one("density"), nx.density(d.G), what="density")
    same(d.one("triangles"), sum(nx.triangles(c.G).values()) // 3, what="triangles")
    same(d.one("clustering"), nx.transitivity(d.G), what="clustering")
    same_map(d.col("clustering", "clustering", "--local"), nx.clustering(d.G), what="local clustering")
    same(d.kv("components")["components"], nx.number_connected_components(d.G), what="components")
    same_map(d.col("betweenness", "betweenness", "--exact"), nx.betweenness_centrality(d.G, normalized=False), 1e-7, "betweenness")
    same_map(d.col("closeness", "closeness"), nx.closeness_centrality(d.G), what="closeness")
    if (d.one("has-cycle"), d.one("bipartite")) != ("yes", "no"):
        raise Mismatch("a self-loop is a cycle, and rules out two sides")
    if sorted(int(r["vertex"]) for r in d.raw("articulation")) != sorted(nx.articulation_points(d.G)):
        raise Mismatch("articulation points")
    if len(d.raw("bridges")) != len(list(nx.bridges(d.G))):
        raise Mismatch("bridges")
    if len(d.raw("edges")) != d.G.number_of_edges():
        raise Mismatch("edges are missing from the listing")


@check("repeated edges", "u", has_edges)
def _(c):
    e = list(c.G.edges())
    src, out = c.path + ".dup.txt", c.path + ".dup"
    open(src, "w").write("\n".join(f"{a} {b}" for a, b in e + [x[::-1] for x in e[::2]]) + "\n")
    p = subprocess.run([BG, "import", src, "-o", out], capture_output=True, text=True)
    if f"note: {len(e[::2])} repeated" not in p.stderr:
        raise Mismatch("no note about repeated edges")
    subprocess.run([BG, "import", src, "-o", out + "1", "--simple"], capture_output=True, check=True)
    if len(load_all(out + "1")[1]) != 2 * len(e):
        raise Mismatch("--simple left repeats")
    # a doubled edge is never a bridge
    M = ig.Graph(n=c.n, edges=e + e[::2])
    q = subprocess.run([BG, "bridges", out, "--format", "json"], capture_output=True, text=True, check=True)
    got = len(json.loads(q.stdout)) if q.stdout.strip() else 0
    same(got, len(M.bridges()), what="bridges")


@check("repeated arcs and self-loops", "d", lambda c: c.n >= 3 and has_edges(c))
def _(c):
    e = list(c.G.edges())
    src, out = c.path + ".dup.txt", c.path + ".dup"
    open(src, "w").write("\n".join(f"{a} {b}" for a, b in e + e[::2] + [(v, v) for v in range(0, c.n, 3)] + [(c.n - 1, c.n - 1)]) + "\n")
    subprocess.run([BG, "import", src, "--directed", "-o", out], capture_output=True, check=True)

    def table(command):
        q = subprocess.run([BG, command, out, "--format", "csv"], capture_output=True, text=True, check=True)
        return dict(line.split(",") for line in q.stdout.split()[1:])
    # each pair of vertices has one kind of tie, however often it is listed
    S = nx.DiGraph(x for x in e if x[0] != x[1])
    S.add_nodes_from(range(c.n))
    same_map({k.zfill(3): int(v) for k, v in table("triad-census").items()}, nx.triadic_census(S), what="triad")
    both = sum(S.has_edge(b, a) for a, b in S.edges()) // 2
    got = table("dyad-census")
    if [int(got[k]) for k in ("mutual", "asymmetric", "null")] != [
            both, S.number_of_edges() - 2 * both, c.n * (c.n - 1) // 2 - S.number_of_edges() + both]:
        raise Mismatch("dyads")
    same(int(table("strongly-connected")["strong_components"]), nx.number_strongly_connected_components(S), what="strong components")


@check("generate", "u", lambda c: c.name.startswith("u-") and c.name[2:].isdigit())
def _(c):
    rng = random.Random(c.name)
    n, s = rng.randrange(20, 400) * 2, str(rng.randrange(10**6))
    k = rng.randrange(1, 5)

    def make(model, *args):
        out = c.path + ".gen"
        p = subprocess.run([BG, "generate", "--model", model, "--seed", s, *map(str, args), "-o", out], capture_output=True, text=True)
        if p.returncode:
            raise Mismatch(f"{model}: {p.stderr.strip()[:80]}")
        n, a, *_ = load_all(out)
        if sorted(a) != sorted((y, x) for x, y in a) or len(set(a)) != len(a) or any(x == y for x, y in a):
            raise Mismatch(f"{model}: not a simple undirected graph")
        G = nx.Graph()
        G.add_nodes_from(range(n))
        G.add_edges_from(a)
        return G

    def near(got, mean, var, what):
        if abs(got - mean) > 6 * math.sqrt(var) + 1:
            raise Mismatch(f"{what}: {got}, expected about {mean:.0f}")

    pairs = n * (n - 1) / 2
    G = make("erdos-renyi", "--nodes", n, "--prob", 0.05)
    near(G.number_of_edges(), 0.05 * pairs, 0.05 * 0.95 * pairs, "erdos-renyi edges")
    G = make("barabasi-albert", "--nodes", n, "--m", k)
    if len(G) != n or not nx.is_connected(G) or min(d for _, d in G.degree()) < k or not k * (n - k - 1) <= G.number_of_edges() <= k * n + k * k:
        raise Mismatch(f"barabasi-albert: {G.number_of_edges()} edges for n={n} m={k}")
    G = make("watts-strogatz", "--nodes", n, "--m", 2 * k, "--prob", 0.1)
    if G.number_of_edges() != n * k:
        raise Mismatch(f"watts-strogatz: {G.number_of_edges()} edges, expected {n * k}")
    p = subprocess.run([BG, "generate", "--model", "no-such-model", "--nodes", "9", "--m", "2", "-o", c.path + ".gen"], capture_output=True)
    if p.returncode == 0:
        raise Mismatch("an unknown model name is accepted")
    if set(d for _, d in make("random-regular", "--nodes", n, "--m", 2 * k + 1).degree()) != {2 * k + 1}:
        raise Mismatch("random-regular: degrees differ")
    if not nx.is_isomorphic(make("complete", "--nodes", 9), nx.complete_graph(9)):
        raise Mismatch("complete")
    if not nx.is_isomorphic(make("grid", "--nodes", 16), nx.convert_node_labels_to_integers(nx.grid_2d_graph(4, 4))):
        raise Mismatch("grid")
    if not nx.is_isomorphic(make("grid", "--nodes", 3, "--m", 5), nx.convert_node_labels_to_integers(nx.grid_2d_graph(3, 5))):
        raise Mismatch("grid, rows and columns")
    if not nx.is_isomorphic(make("star", "--nodes", 9), nx.star_graph(8)):
        raise Mismatch("star")
    G = make("sbm", "--nodes", 300, "--blocks", 3, "--probability-in", 0.3, "--probability-out", 0.02)
    near(G.number_of_edges(), 0.3 * 3 * 4950 + 0.02 * 30000, 0.21 * 14850 + 0.0196 * 30000, "sbm edges")


# The kernels switch strategy with size and thread count, so repeat the important
# ones on graphs large enough to reach every branch.
@check("larger graphs", "u", lambda c: c.name.startswith("u-") and c.name[2:].isdigit())
def _(c):
    i = int(c.name[2:])
    n = [400, 1500, 3000, 6000][i % 4]
    if i % 3 == 0:
        G = nx.barabasi_albert_graph(n, 2 + i % 5, seed=i)
    elif i % 3 == 1:
        G = nx.fast_gnp_random_graph(n, (1 + i % 6) / n, seed=i)
    else:
        G = nx.connected_watts_strogatz_graph(n, 6, 0.05, seed=i)
    big = Case(f"big{i}", n, list(G.edges()))
    big.store(os.path.dirname(c.path))
    core, tri = nx.core_number(big.G), sum(nx.triangles(big.G).values()) // 3
    comps = list(nx.connected_components(big.G))
    pr = as_map(big.I.pagerank(damping=0.85))
    bc = as_map(big.I.betweenness()) if n <= 1500 else None
    cc = nx.closeness_centrality(big.G) if n <= 1500 else None
    lv = max(big.I.community_multilevel().modularity for _ in range(3))
    for t in (1, 3, 8):
        T = ("--threads", t)
        same_map(big.col("core", "kcore", *T), core, what=f"core t{t}")
        same(big.one("triangles", *T), tri, what="triangles")
        k = big.kv("components", *T)
        same(k["components"], len(comps), what="components")
        same(k["largest"], max(map(len, comps)), what="largest")
        same_map(big.col("pagerank", "pagerank", *T), pr, 1e-7, "pagerank")
        if bc:
            same_map(big.col("betweenness", "betweenness", "--exact", *T), bc, 1e-7, "betweenness")
            same_map(big.col("closeness", "closeness", *T), cc, what="closeness")
        g = groups(big, "--algorithm", "louvain", *T)
        q = nx.community.modularity(big.G, g.values())
        if q < lv - 0.03:
            raise Mismatch(f"louvain Q {q:.4f} at {t} threads, igraph {lv:.4f}")


# ----------------------------------------------------------------- graphs
def cases(count, seed):
    rng = random.Random(seed)

    def weights(E):
        return [(a, b, rng.choice([1.0, 2.0, 0.5, rng.randint(1, 9) / 10, round(rng.uniform(0.1, 9), 3)])) for a, b in E]

    fixed = {
        "pair": (2, [(0, 1)]), "single": (1, []), "empty3": (3, []),
        "path": (9, [(i, i + 1) for i in range(8)]), "cycle": (8, [(i, (i + 1) % 8) for i in range(8)]),
        "star": (12, [(0, i) for i in range(1, 12)]), "complete": (7, list(itertools.combinations(range(7), 2))),
        "bip": (9, [(a, b) for a in range(4) for b in range(4, 9)]),
        "two-cliques": (10, list(itertools.combinations(range(5), 2)) + list(itertools.combinations(range(5, 10), 2)) + [(4, 5)]),
        "apart": (11, list(itertools.combinations(range(4), 2)) + [(5, 6), (6, 7), (9, 10)]),
        "grid": (25, [(5 * r + k, 5 * r + k + 1) for r in range(5) for k in range(4)] + [(5 * r + k, 5 * r + k + 5) for r in range(4) for k in range(5)]),
        "karate": (34, list(nx.karate_club_graph().edges())),
    }
    for name, (n, E) in fixed.items():
        yield Case("u-" + name, n, E)
        yield Case("w-" + name, n, weights(E), weighted=True)
        yield Case("d-" + name, n, E, directed=True)
        yield Case("x-" + name, n, weights(E), directed=True, weighted=True)
    for i in range(count):
        n = rng.randint(3, 45)
        p = rng.choice([0.5, 1, 1.5, 2.5, 4, 8]) / n
        E = [(a, b) for a, b in itertools.combinations(range(n), 2) if rng.random() < p]
        if i % 5 == 0:  # tree plus a few extra edges
            E = sorted({(rng.randrange(b), b) for b in range(1, n)})
        if i % 7 == 0:  # bipartite
            E = [(a, b) for a, b in E if (a < n // 2) != (b < n // 2)]
        D = [(a, b) for a, b in itertools.permutations(range(n), 2) if rng.random() < p]
        yield Case(f"u-{i}", n, E)
        yield Case(f"w-{i}", n, weights(E), weighted=True)
        yield Case(f"d-{i}", n, D, directed=True)
        yield Case(f"x-{i}", n, weights(D), directed=True, weighted=True)


def audit(job):
    """Every check on every `of`-th graph, starting at `part`."""
    part, of, a = job
    folder = os.path.join(TMP, str(part))  # workers must not share files
    os.makedirs(folder)
    only = [x for x in a.only.split(",") if x]
    ran, bad = collections.Counter(), collections.defaultdict(list)
    for i, c in enumerate(cases(a.graphs, a.seed)):
        if i % of != part:
            continue
        c.store(folder)
        kind = {(False, False): "u", (True, False): "d", (False, True): "w", (True, True): "x"}[c.directed, c.weighted]
        for name, kinds, when, fn in CHECKS:
            if kind not in kinds or (only and not any(o in name for o in only)) or not when(c):
                continue
            ran[name] += 1
            try:
                fn(c)
            except Mismatch as e:
                bad[name].append((i, c.name, str(e)))
            except Exception as e:  # a broken check must never read as a pass
                bad[name].append((i, c.name, f"{type(e).__name__}: {e}"))
    return ran, dict(bad)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--graphs", type=int, default=60, help="random graphs of each kind")
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--only", default="")
    ap.add_argument("--jobs", type=int, default=max(1, min(12, (os.cpu_count() or 2) // 2)))
    a = ap.parse_args()
    ran, bad = collections.Counter(), collections.defaultdict(list)
    with multiprocessing.get_context("fork").Pool(a.jobs) as pool:
        for r, b in pool.imap_unordered(audit, [(k, a.jobs, a) for k in range(a.jobs)]):
            ran += r
            for name, f in b.items():
                bad[name] += f
    for name, *_ in CHECKS:
        if a.only and not ran[name]:
            continue
        f = sorted(bad[name])
        print(f"{'ok  ' if ran[name] and not f else 'FAIL'} {name:48s} {ran[name] - len(f)}/{ran[name]}")
        for _, who, why in f[:3]:
            print(f"       {who}: {why[:150]}")
    total = sum(map(len, bad.values()))
    print(f"{sum(ran.values())} comparisons, {total} mismatches in {sum(1 for f in bad.values() if f)} of {len(CHECKS)} checks")
    shutil.rmtree(TMP, ignore_errors=True)
    sys.exit(1 if total or not all(ran[n] or a.only for n, *_ in CHECKS) else 0)


if __name__ == "__main__":
    main()
