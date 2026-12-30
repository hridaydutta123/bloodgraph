import subprocess, sys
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
    assert out.startswith("bloodgraph 0.")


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
