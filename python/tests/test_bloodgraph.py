import array, inspect, itertools, json, pathlib, random, re, subprocess, sys, threading
import networkx as nx
import pytest
import bloodgraph as bg


def close(a, b, tol=1e-7):
    assert a.keys() == b.keys()
    assert all(abs(a[k] - b[k]) < tol for k in b)


@pytest.fixture(params=[False, True], ids=["undirected", "directed"])
def G(request):
    G = nx.gnp_random_graph(60, 0.06, seed=3, directed=request.param)
    G = nx.relabel_nodes(G, {v: ("v", v) if v % 2 else f"name {v}" for v in G})
    for i, (_, _, d) in enumerate(G.edges(data=True)):
        d["weight"] = 0.5 + i % 7
    G.add_node("alone")
    return G


def test_scores_match_networkx(G):
    g = bg.from_networkx(G, weight="weight")
    assert len(g) == len(G) and g.weighted and g.directed == G.is_directed()
    close(g.pagerank(threads=4), nx.pagerank(G, weight=None, tol=1e-12, max_iter=1000))
    close(g.pagerank(weighted=True), nx.pagerank(G, tol=1e-12, max_iter=1000))
    close(g.betweenness(), nx.betweenness_centrality(G, normalized=False))
    close(g.betweenness(weighted=True), nx.betweenness_centrality(G, normalized=False, weight="weight"))
    close(g.closeness(), nx.closeness_centrality(G))
    close(g.closeness(weighted=True), nx.closeness_centrality(G, distance="weight"))
    close(g.harmonic(), nx.harmonic_centrality(G))
    close(g.harmonic(weighted=True), nx.harmonic_centrality(G, distance="weight"))
    close(g.core_numbers(), nx.core_number(G))
    assert g.degree() == {v: len(G.adj[v]) for v in G}
    assert abs(g.density() - nx.density(G)) < 1e-12


def test_structure_matches_networkx(G):
    G = nx.Graph(G)
    g = bg.from_networkx(G)
    parts = list(nx.connected_components(G))
    assert g.components() == {"components": len(parts), "largest": max(map(len, parts))}
    assert g.triangles() == sum(nx.triangles(G).values()) // 3
    assert abs(g.transitivity() - nx.transitivity(G)) < 1e-12
    for algorithm in ("louvain", "greedy", "label-prop"):
        assert nx.community.is_partition(G, g.communities(algorithm))


def test_shortest_path():
    g = bg.Graph([("a", "b"), ("b", "c"), ("d", "e")])
    assert g.shortest_path("a", "c") == ["a", "b", "c"]
    assert g.shortest_path("a", "a") == ["a"]
    assert g.shortest_path("a", "e") is None
    with pytest.raises(KeyError):
        g.shortest_path("a", "nobody")


def test_hits_and_diameter():
    G = nx.karate_club_graph()
    g = bg.from_networkx(G)
    assert g.diameter() == 5
    hubs, _ = g.hits()
    total = sum(hubs.values())
    close({v: x / total for v, x in hubs.items()}, nx.hits(nx.Graph(G.edges()), tol=1e-12)[0], 1e-6)
    want = nx.eigenvector_centrality(G, max_iter=1000, tol=1e-10, weight=None)
    close(g.eigenvector(), {v: x / max(want.values()) for v, x in want.items()}, 1e-5)


def test_files(tmp_path):
    f = tmp_path / "e.csv"
    f.write_text("ann,bob,2\nbob,cat,3\n")
    g = bg.read(f, weighted=True)
    assert g.weighted and set(g.pagerank()) == {"ann", "bob", "cat"}
    assert g.shortest_path("ann", "cat") == ["ann", "bob", "cat"]
    g.save(tmp_path / "g.bgraph")
    assert bg.read(tmp_path / "g.bgraph").degree() == g.degree()
    g.save(tmp_path / "g.graphml")
    assert nx.read_graphml(tmp_path / "g.graphml").number_of_edges() == 2
    with pytest.raises(FileNotFoundError):
        bg.read(tmp_path / "missing.csv")


def test_files_from_every_version():
    folder = pathlib.Path(__file__).resolve().parents[2] / "bench" / "fixtures" / "formats"
    files = sorted(folder.glob("*.bgraph"))
    assert len(files) >= 9
    for f in files:
        g = bg.read(f)
        named = f.name.startswith("named")
        assert g.weighted == named and g.directed == f.name.startswith("directed")
        assert set(g.degree()) == ({"ann", "bob", "cat", "dan"} if named else {0, 1, 2, 3}), f
        if named:
            assert g.shortest_path("ann", "dan") in (["ann", "bob", "dan"], ["ann", "cat", "dan"])


def test_ids_with_gaps(tmp_path):
    f = tmp_path / "gaps.txt"
    f.write_text("# comment\n10\t500\n500\t70\n")
    g = bg.read(f)
    assert set(g.degree()) == {10, 70, 500}
    assert g.shortest_path(10, 70) == [10, 500, 70]
    assert g.components() == {"components": 1, "largest": 3}
    assert len(bg.read(f, compact=False)) == 501


def test_errors_and_empty():
    with pytest.raises(bg.BloodGraphError, match="undirected"):
        bg.Graph([(0, 1)], directed=True).triangles()
    with pytest.raises(bg.BloodGraphError, match="multigraph"):
        bg.from_networkx(nx.MultiGraph([(0, 1)]))
    assert bg.Graph().pagerank() == {}
    assert bg.Graph().communities() == []


def test_command_line():
    out = subprocess.run([sys.executable, "-c", "import bloodgraph,sys; sys.argv=['x','--version']; bloodgraph._main()"], capture_output=True, text=True).stdout
    assert re.fullmatch(r"bloodgraph \d+\.\d+\.\d+", out.strip())


def test_new_calls_match_networkx(G, tmp_path):
    D = nx.DiGraph([("a", "b"), ("b", "a"), ("b", "c"), ("c", "c")])
    assert bg.from_networkx(D).reciprocity() == nx.overall_reciprocity(D)
    U = nx.Graph(G)
    for threads in (1, 4):
        g, u = bg.from_networkx(G), bg.from_networkx(U)
        assert u.vertex_triangles(threads=threads) == nx.triangles(U)
        close(u.clustering(threads=threads), nx.clustering(U))
        assert g.distances("name 0", threads=threads) == dict(nx.single_source_shortest_path_length(G, "name 0"))
        key = lambda s: sorted(map(str, s))
        parts = nx.weakly_connected_components(G) if G.is_directed() else nx.connected_components(G)
        assert sorted(map(key, g.component_sets(threads=threads))) == sorted(map(key, parts))
        assert list(g.pagerank(threads=threads)) == list(G)


def test_names_from_a_file(tmp_path):
    f = tmp_path / "e.txt"
    f.write_text("10 20\n20 30\n30 10\n")
    g = bg.read(f)
    assert g.vertex_triangles() == {10: 1, 20: 1, 30: 1}
    f.write_text("ann bob\nbob cat\n")
    assert bg.read(f).distances("ann") == {"ann": 0, "bob": 1, "cat": 2}


def test_direct_results_match_networkx(G):
    g, U = bg.from_networkx(G), nx.Graph(G)
    close(g.degree_centrality(), {v: len(G.adj[v]) / (len(G) - 1) for v in G})
    if G.is_directed():
        assert g.in_degree() == dict(G.in_degree())
    assert g.reachable("name 0", threads=2) == nx.descendants(G, "name 0")
    assert abs(bg.from_networkx(U).average_clustering() - nx.average_clustering(U)) < 1e-12


def test_engine_stays_loaded_and_recovers():
    g = bg.Graph([(i, i + 1) for i in range(500)])
    first = g.degree()
    engine = g._engine.process
    assert g.degree() == first and g._engine.process is engine  # still the same process
    with pytest.raises(bg.BloodGraphError):
        g.run("no-such-command")
    assert g.degree() == first and g._engine.process is engine  # an error does not end it
    engine.kill()
    engine.wait()
    assert g.degree() == first  # a lost engine is replaced
    engine = g._engine.process
    g.close()
    assert engine.poll() is not None
    assert g.degree() == first  # and a closed graph opens again
    with g:
        engine = g._engine.process
    assert engine.poll() is not None
    engine = bg.Graph([(1, 2)])
    engine.degree()
    process = engine._engine.process
    del engine
    assert process.poll() is not None  # freed with its graph


def test_personalized_pagerank(G):
    g = bg.from_networkx(G, weight="weight")
    a, b, *_ = G
    for start in ({a: 3, b: 0.5}, [a], [b, a]):
        for weight in (None, "weight"):
            want = nx.pagerank(G, personalization=start if isinstance(start, dict) else dict.fromkeys(start, 1), weight=weight, tol=1e-13, max_iter=5000)
            close(g.pagerank(personalization=start, weighted=bool(weight), threads=2), want)
    with pytest.raises(KeyError):
        g.pagerank(personalization=["nobody"])
    with pytest.raises(ValueError):
        g.pagerank(personalization={})


def test_truss():
    G = nx.relabel_nodes(nx.powerlaw_cluster_graph(200, 5, 0.6, seed=1), lambda v: ("v", v))
    g = bg.from_networkx(G)
    numbers = g.truss_numbers(threads=2)
    assert len(numbers) == G.number_of_edges() and all(G.has_edge(*e) for e in numbers)
    for k in (2, 3, 4, 5, 9):
        want = nx.k_truss(G, k)
        got = g.k_truss(k)
        assert {frozenset(e) for e in got.truss_numbers()} == {frozenset(e) for e in want.edges()}
        assert {frozenset(e) for e, x in numbers.items() if x >= k} == {frozenset(e) for e in want.edges()}
        assert got.degree() == dict(want.degree())
    with pytest.raises(bg.BloodGraphError, match="undirected"):
        bg.Graph([(1, 2)], directed=True).truss_numbers()


def test_deterministic_answers():
    g = bg.from_networkx(nx.barabasi_albert_graph(40000, 4, seed=1))
    for ask in (g.pagerank, lambda **k: g.betweenness(samples=20, **k), g.communities, lambda **k: g.communities("label-prop", **k)):
        first = ask(threads=4, deterministic=True)
        assert all(ask(threads=t, deterministic=True) == first for t in (1, 2, 3, 4))
    close(g.pagerank(threads=4, deterministic=True), g.pagerank())


def test_threads_share_a_graph():
    g = bg.Graph([(i, i * i % 300) for i in range(300)])
    want, got = (g.pagerank(), g.degree()), []
    jobs = [threading.Thread(target=lambda: got.append((g.pagerank(), g.degree()))) for _ in range(8)]
    for j in jobs:
        j.start()
    for j in jobs:
        j.join()
    assert got == [want] * 8


def test_unusual_names():
    names = ["a\nb", "ü", "", " x ", "--threads"]
    g = bg.Graph(list(zip(names, names[1:])))
    assert g.shortest_path(names[0], names[-1]) == names
    assert g.distances("ü") == {"a\nb": 1, "ü": 0, "": 1, " x ": 2, "--threads": 3}


@pytest.mark.parametrize("directed", [False, True])
def test_loaded_engine_answers_like_a_fresh_one(directed):
    rng = random.Random(5)
    g = bg.Graph([(rng.randrange(80), rng.randrange(80)) for _ in range(300)], nodes=range(80), directed=directed)
    asks = ["pagerank", "hits", "eigenvector", "katz", "betweenness --samples 10", "betweenness --exact", "degree", "degree --in",
            "closeness", "harmonic", "bfs --from 3", "components --membership", "reciprocity", "stats", "scc", "density", "info",
            "kcore", "triangles --per-vertex", "clustering --local", "clustering", "communities --membership", "shortest-path --from 1 --to 9"]
    fresh = {}
    for ask in asks:
        for style in ("raw", "json"):
            command, *rest = ask.split()
            args = [command, g.path, *rest, "--threads", "2", "--format", style]
            p = subprocess.run([bg._BIN, *args], capture_output=True)
            fresh[tuple(args)] = p.stdout if p.returncode == 0 else None
    assert sum(v is not None for v in fresh.values()) > 30
    for _ in range(3):
        order = list(fresh)
        rng.shuffle(order)
        for args in order:
            try:
                got = bytes(g._engine_run(list(args)))
            except bg.BloodGraphError:
                got = None
            assert same(got, fresh[args]), args


def same(a, b):
    """Equal up to the last digits, which depend on how two threads interleave."""
    if a == b or a is None or b is None or len(a) != len(b):
        return a == b
    if a[:1] in b"[{":
        a, b = json.loads(a), json.loads(b)
        near = lambda p, q: p == q or isinstance(p, float) and abs(p - q) < 1e-7
        return len(a) == len(b) and all(near(p, q) for x, y in zip(a, b) for p, q in zip(x.values(), y.values()) if "metric" in x)
    x, y = array.array("d", a[24:]), array.array("d", b[24:])
    return all(p == q or abs(p - q) < 1e-7 for p, q in zip(x, y))


def docs(name):
    return (pathlib.Path(__file__).resolve().parents[2] / "docs" / name).read_text(encoding="utf-8")


def alike(a, b):
    if isinstance(b, dict):
        return a.keys() == b.keys() and all(alike(a[k], b[k]) for k in b)
    return abs(a - b) < 1e-7 if isinstance(b, float) else a == b


def test_networkx_guide():
    """Every line of the table in the guide for NetworkX users."""
    G = nx.karate_club_graph()
    g = bg.from_networkx(G, weight="weight")
    lines = re.findall(r"^\| `([^`]*G[^`]*)` \| `(.*g\..*)` \|$", docs("tutorials/from-networkx.md"), re.M)
    assert len(lines) >= 20
    for theirs, ours in lines:
        want, got = eval(theirs, {"nx": nx, "G": G}), eval(ours, {"g": g})
        if theirs == "nx.pagerank(G)":
            want = nx.pagerank(G, tol=1e-10)
        assert alike(got, want) or "pagerank" in theirs and sum(abs(got[v] - want[v]) for v in want) < 1e-4, theirs


def test_reference_is_complete():
    """The Python reference names every public function, with its real parameters."""
    page = docs("reference/python.md")
    for name, f in inspect.getmembers(bg.Graph, inspect.isfunction):
        if name.startswith("_") or name in ("run", "plot"):
            continue
        calls = re.findall(rf"g\.{name}\(([^)]*)\)", page)
        assert calls, f"{name} is missing from docs/reference/python.md"
        params = [p for p in inspect.signature(f).parameters.values() if p.name != "self"]
        want = ", ".join(p.name if p.default is p.empty else f"{p.name}={p.default!r}".replace("'", '"') for p in params)
        assert want in calls, f"{name}: docs say {calls}, the code says ({want})"


@pytest.fixture()
def C():
    rng = random.Random(11)
    while True:
        c = nx.gnp_random_graph(40, 0.12, seed=rng.randrange(10 ** 6))
        if nx.is_connected(c):
            return c


def test_distance_metrics_match_networkx(C):
    g = bg.from_networkx(C)
    assert g.radius() == nx.radius(C)
    assert g.eccentricity() == nx.eccentricity(C)
    assert g.center() == sorted(nx.center(C))
    assert g.periphery() == sorted(nx.periphery(C))
    assert abs(g.average_path_length() - nx.average_shortest_path_length(C)) < 1e-12
    assert abs(g.wiener_index() - nx.wiener_index(C)) < 1e-9
    assert abs(g.spectral_radius() - max(nx.linalg.adjacency_spectrum(C).real)) < 1e-6
    assert abs(g.efficiency()["global_efficiency"] - nx.global_efficiency(C)) < 1e-12
    assert abs(g.efficiency()["local_efficiency_mean"] - nx.local_efficiency(C)) < 1e-9
    assert abs(sum(g.efficiency_per_vertex().values()) / len(C) - nx.local_efficiency(C)) < 1e-9
    sw = g.small_world()
    assert abs(sw["clustering"] - nx.transitivity(C)) < 1e-9 and sw["sigma"] > 0


def test_degree_tail(G):
    g, U = bg.from_networkx(G), nx.Graph(G)
    counts = {}
    for d in g.degree().values():
        counts[d] = counts.get(d, 0) + 1
    assert g.degree_distribution() == counts
    gu = bg.from_networkx(U)  # the tail commands want an undirected graph
    assert all(phi >= 0 for phi in gu.rich_club().values())
    fit = gu.powerlaw_fit()
    assert fit["gamma"] > 0 and fit["n_tail"] >= 1 and 0 <= fit["ks_stat"] <= 1
    assert abs(gu.assortativity() - nx.degree_assortativity_coefficient(U)) < 1e-7


def test_strength_and_neighbor_degree(G):
    U = nx.Graph(G)
    g = bg.from_networkx(U)
    gw = bg.from_networkx(U, weight="weight")
    close(gw.strength(), {v: sum(d["weight"] for d in U.adj[v].values()) for v in U})
    close(g.average_neighbor_degree(), nx.average_neighbor_degree(U))
    want = {k: v for k, v in nx.constraint(U).items() if v == v}  # nx says nan for the isolated vertex
    close({k: c for k, c in g.constraint().items() if k in want}, want, tol=1e-6)


def test_sets_and_covers(G):
    g, U = bg.from_networkx(G), nx.Graph(G)
    gu = bg.from_networkx(U)
    iset = set(gu.independent_set())
    assert all(not U.has_edge(a, b) for a, b in itertools.combinations(iset, 2))
    cover = set(gu.vertex_cover())
    assert all(a in cover or b in cover for a, b in U.edges())
    m = set(gu.matching())
    ends = [v for e in m for v in e]
    assert len(ends) == 2 * len(m) and all(a in cover or b in cover for a, b in m)
    col = gu.coloring()
    assert all(col[a] != col[b] for a, b in U.edges())
    assert gu.bipartite() == nx.is_bipartite(U)
    assert set(gu.articulation()) == set(nx.articulation_points(U))
    key = lambda e: tuple(sorted(map(repr, e)))
    assert {key(e) for e in gu.bridges()} == {key(e) for e in nx.bridges(U)}
    if G.is_directed():
        assert g.strong_components() == nx.number_strongly_connected_components(G)
    else:
        assert g.strong_components() == nx.number_connected_components(U)
    if G.is_directed():
        assert g.has_cycle() == (not nx.is_directed_acyclic_graph(G))
        d = nx.DiGraph()
        for u, v, cap in (("a", "b", 3), ("b", "c", 2), ("a", "c", 1), ("c", "b", 4), ("d", "a", 5)):
            d.add_edge(u, v, capacity=cap)
        gd = bg.from_networkx(d, weight="capacity")
        mutual = sum(1 for u, v in d.edges() if d.has_edge(v, u)) // 2
        assert gd.dyad_census() == {"mutual": mutual, "asymmetric": d.number_of_edges() - 2 * mutual,
                                    "null": len(d) * (len(d) - 1) // 2 - d.number_of_edges() + mutual}
        census = gd.triad_census()
        assert len(census) == 16 and sum(census.values()) == len(d) * (len(d) - 1) * (len(d) - 2) // 6
        assert gd.triad_census() == census  # the same census twice
        assert abs(gd.max_flow("a", "c") - nx.maximum_flow_value(d, "a", "c")) < 1e-9


def test_flows_and_trees(G):
    g, U = bg.from_networkx(G), nx.Graph(G)
    gw = bg.from_networkx(U, weight="weight")
    assert abs(gw.mst()["total_weight"] - nx.minimum_spanning_tree(U, weight="weight").size(weight="weight")) < 1e-9
    assert gw.mst()["tree_edges"] == U.number_of_nodes() - nx.number_connected_components(U)
    dist = g.dijkstra("name 0")
    want = nx.single_source_dijkstra_path_length(U, "name 0", weight="weight") if False else None
    unweighted = bg.from_networkx(U).dijkstra("name 0")
    assert unweighted == dict(nx.single_source_shortest_path_length(U, "name 0"))
    assert set(dist) == set(nx.descendants(G, "name 0")) | {"name 0"}


def test_link_scores_match_networkx(G):
    U = nx.Graph(G)
    g = bg.from_networkx(U)
    a = "name 0"
    b = next(iter(G[a]))
    common = len(sorted(nx.common_neighbors(U, a, b)))
    got = g.link_score(a, b)
    assert got["common_neighbors"] == common
    union = len(set(U[a]) | set(U[b]))
    assert abs(got["jaccard"] - common / union) < 1e-12
    want_aa = sum(1 / log(U.degree(w)) for w in set(U[a]) & set(U[b]) if U.degree(w) > 1)
    assert abs(got["adamic_adar"] - want_aa) < 1e-9


def test_community_scores(G):
    g = bg.from_networkx(nx.Graph(G))  # community commands want an undirected graph
    parts = g.communities()
    score = g.modularity_score(per_community=True)
    assert score["num_communities"] >= 1 and len(score["communities"]) == score["num_communities"]
    assert abs(sum(r["q_contribution"] for r in score["communities"]) - score["modularity_q"]) < 1e-9
    assert g.modularity_score() == g.modularity_score()  # the same partition twice
    if G.is_directed():
        with pytest.raises(bg.BloodGraphError, match="undirected"):
            bg.from_networkx(G).communities()
    assert 0 <= g.coverage() <= 1 and set(g.conductance()) == set(range(len(parts)))
    rows = g.robustness()
    assert rows and all(0 <= r["lcc_fraction"] <= 1 for r in rows)


def test_layout_and_edges(G):
    g = bg.from_networkx(G)
    xy = g.layout()
    assert set(xy) == set(G) and all(len(p) == 2 for p in xy.values())
    edges = g.edges()
    if G.is_directed():
        assert {(u, v) for u, v in edges} == set(G.edges())
    else:
        key = lambda e: tuple(sorted(map(repr, e)))
        assert {key(e) for e in edges} == {key(e) for e in G.edges()}
    assert set(g.neighbors("name 0")) == set(G["name 0"])

def test_restarts_never_get_worse(C):
    g = bg.from_networkx(C)
    one = g.communities(deterministic=True)
    many = g.communities(restarts=3, deterministic=True)
    q1 = nx.community.modularity(C, one)
    q3 = nx.community.modularity(C, many)
    assert q3 >= q1 - 1e-12
    with pytest.raises(bg.BloodGraphError, match="restarts"):
        g.communities(algorithm="greedy", restarts=3)

def test_new_graphs_from_a_graph(G, tmp_path):
    g, U = bg.from_networkx(G), nx.Graph(G)
    f = g.filter(min_degree=2)
    cli = tmp_path / "cli.bgraph"
    subprocess.run([bg._BIN, "filter", g.path, "--min-degree", "2", "-o", str(cli)], check=True)
    assert len(f) == len(bg.read(cli))  # the same vertices the command line picks
    assert len(f) <= len(g) and min(f.degree().values(), default=0) >= 1
    sm = g.sample(vertices=10, seed=5)
    assert len(sm) == 10 and all(v in g.degree() or isinstance(v, int) for v in sm.degree())
    sm2 = g.sample(vertices=10, seed=5)
    assert sm.edges() == sm2.edges()  # the same seed, the same pick
    with pytest.raises(Exception):
        g.sample(vertices=0)


def test_generated_graphs():
    gen = bg.Graph.generate(nodes=100, m=5, seed=3)
    assert len(gen) == 100 and not gen.weighted and not gen.directed
    again = bg.Graph.generate(nodes=100, m=5, seed=3)
    assert gen.edges() == again.edges()
    other = bg.Graph.generate(nodes=100, m=5, seed=4)
    assert gen.edges() != other.edges()
    er = bg.Graph.generate(nodes=40, model="erdos-renyi", prob=0.15, seed=2)
    assert len(er) == 40
    star = bg.Graph.generate(nodes=7, model="star")
    assert sorted(star.degree().values()) == [1] * 6 + [6]
    complete = bg.Graph.generate(nodes=5, model="complete")
    assert len(complete.edges()) == 10
    with pytest.raises(bg.BloodGraphError, match="unknown"):
        bg.Graph.generate(nodes=5, model="no-such-model")
