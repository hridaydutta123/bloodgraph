#!/usr/bin/env python3
"""--deterministic: the same bytes on every run, with 1, 2, 5 and all threads, for every command.
--normal leaves the option out and lists what differs, and by how much.

Also checks that the answers are as good: PageRank against the normal mode, communities by modularity.
"""
import collections, concurrent.futures, os, pathlib, random, subprocess, sys, tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
BG = os.environ.get("BG", str(ROOT / "bloodgraph"))
NORMAL = "--normal" in sys.argv  # without --deterministic: shows what differs, and by how much
MOST = os.cpu_count() or 4
QUICK = """info|stats|degree|degree --centrality|degree --in|pagerank|pagerank --weighted|hits|betweenness --samples 40|betweenness --samples 5 --weighted
edge-betweenness --samples 40|eigenvector|katz|katz --weighted|strength|components --membership|strongly-connected|scc
has-cycle|triangles|triangles --per-vertex|clustering --local|clustering --average|clustering --weighted|clustering --weighted-clustering|transitivity
kcore|ktruss|pagerank --from 0,1,2|assortativity|reciprocity|dyad-census|rich-club|density|diameter --approximate|spectral-radius|powerlaw-fit|degree-distribution
average-neighbor-degree|bipartite --membership|bfs --from 0|dijkstra --from 0|mst|articulation|bridges|communities --membership
communities --membership --algorithm label-prop|conductance|coverage|modularity-score|modularity-score --per-community|coloring --membership
independent-set --membership|matching --membership|vertex-cover --membership|edges|constraint|robustness --samples 5"""
# These start from every vertex, or look at every pair, so only the smallest graphs get them.
SLOW = """harmonic --weighted --top 5|betweenness --exact|betweenness --exact --weighted|edge-betweenness --exact|closeness|closeness-weighted|harmonic|harmonic --weighted
constraint --weighted|triad-census|diameter --exact|radius|center|periphery|wiener-index|eccentricity|average-path-length|small-world|efficiency
efficiency-per-vertex|reachability|communities --membership --algorithm greedy|max-flow --from 0 --to 9|shortest-path --from 0 --to 9
link-score --from 0 --to 9|link-prediction --from 0 --to 9|robustness|robustness --strategy random|layout|analyze"""
BIG_SKIP = ("harmonic --weighted", "constraint", "robustness", "betweenness --samples 5 --weighted", "rich-club",
            "dyad-census", "vertex-cover", "coloring", "independent-set", "dijkstra", "mst")


def out(*args):
    p = subprocess.run([BG, *map(str, args)], capture_output=True, text=True)
    return p.stdout if p.returncode == 0 else None


def split(lines):
    return lines.replace("\n", "|").split("|")


def apart(texts):
    """The largest relative difference between scores of the same vertex in several outputs."""
    tables = [column(t) for t in texts]
    return max(abs(float(x) - float(t[v])) / max(abs(float(x)), abs(float(t[v])), 1e-300) for t in tables[1:] for v, x in tables[0].items())


def column(text, i=-1):
    return {r[0]: r[i] for r in (l.split(",") for l in text.splitlines()[1:])}


def modularity(edges, label):
    inside, degree = 0, collections.Counter()
    for a, b in edges:
        inside += label[a] == label[b]
        degree[label[a]] += 1
        degree[label[b]] += 1
    m = len(edges)
    return inside / m - sum((d / (2 * m)) ** 2 for d in degree.values())


def main():
    problems, compared, worked, refused = [], 0, set(), set()
    with tempfile.TemporaryDirectory() as t:
        graphs = []
        for name, big, *args in (("ba", 1, "--model", "barabasi-albert", "--nodes", 60000, "--m", 6), ("ws", 1, "--model", "watts-strogatz", "--nodes", 50000, "--m", 8, "--prob", .1),
                                 ("sbm", 0, "--model", "sbm", "--nodes", 6000, "--blocks", 12, "--probability-in", .05, "--probability-out", .001)):
            g = f"{t}/{name}.bgraph"
            assert out("generate", *args, "--seed", 5, "-o", g) is not None
            graphs.append((name, big, g))
        out("export", graphs[0][2], "-o", f"{t}/d.csv")
        out("import", f"{t}/d.csv", "--directed", "--unweighted", "-o", f"{t}/d.bgraph")
        graphs.append(("directed", 1, f"{t}/d.bgraph"))
        for name, flag in (("weighted", []), ("weighted directed", ["--directed"])):
            r = random.Random(7)
            with open(f"{t}/w.csv", "w") as f:
                f.writelines(f"{r.randrange(1500)},{int(1500 * r.random() ** 2)},{r.random() * 9 + .1:.4f}\n" for _ in range(9000))
            out("import", f"{t}/w.csv", "--weighted", *flag, "-o", f"{t}/{name}.bgraph")
            graphs.append((name, 0, f"{t}/{name}.bgraph"))
        # Many tight clusters with neighbouring numbers, beside a network that converges slowly.
        # Steps longer than normal once made PageRank diverge here, the same way on every run.
        with open(f"{t}/clusters.csv", "w") as f:
            f.writelines(f"{i},{i + 1}\n" for i in range(40000))
            for k in range(300):
                base = 40001 + 40 * k
                f.writelines(f"{base + i},{base + 20 + j}\n" for i in range(20) for j in range(20))
        out("import", f"{t}/clusters.csv", "-o", f"{t}/clusters.bgraph")
        graphs.append(("clusters", 1, f"{t}/clusters.bgraph"))
        for name, big, g in graphs:
            lines = [x for x in split(QUICK) if not (big and x.startswith(BIG_SKIP))] + (split(SLOW) if name.startswith("weighted") else [])

            def compare(line):
                cmd, *flags = line.split()
                mode = [] if NORMAL else ["--deterministic"]
                return line, [out(cmd, g, *flags, "--format", "csv", *mode, "--threads", k) for k in (MOST, 1, 2, 5, MOST)]

            with concurrent.futures.ThreadPoolExecutor(4) as pool:
                for line, texts in pool.map(compare, lines):
                    compared += len(texts) - 1
                    if None in texts:
                        refused.add(line)
                        if any(texts):
                            problems.append(f"{name}: {line} works only sometimes")
                        continue
                    worked.add(line)
                    if len(set(texts)) > 1:
                        problems.append(f"{name}: {line} differs between runs or numbers of threads, " + ("in the groups" if "communities" in line else f"by up to {apart(texts):.0e} of a score"))
            if NORMAL:
                continue
            a, b = (column(out("pagerank", g, "--format", "csv", "--threads", 4, *x)) for x in ([], ["--deterministic"]))
            if min(map(float, b.values())) <= 0 or abs(sum(map(float, b.values())) - 1) > 1e-9:
                problems.append(f"{name}: PageRank scores are not positive with a total of 1")
            gap = sum(abs(float(a[v]) - float(b[v])) for v in a)
            print(f"{name}: PageRank differs from the normal mode by {gap:.1e} in total", end="")
            if gap > 2e-7:
                problems.append(f"{name}: PageRank is off by {gap}")
            if "directed" not in name:
                rows = [l.split(",") for l in out("edges", g, "--format", "csv").splitlines()[1:]]
                edges = [(r[0], r[1]) for r in rows if int(r[0]) <= int(r[1])]
                for algo in ("louvain", "label-prop"):
                    q = [modularity(edges, column(out("communities", g, "--algorithm", algo, "--membership", "--format", "csv", "--threads", 4, *x))) for x in ([], ["--deterministic"])]
                    print(f", {algo} modularity {q[0]:.4f} -> {q[1]:.4f}", end="")
                    if algo == "louvain" and q[1] < q[0] - 0.02 or name == "sbm" and min(q) < 0.7:  # 12 clear groups: 0.737
                        problems.append(f"{name}: {algo} finds poor groups: {q}")
            print()
    for line in sorted(refused - worked):
        problems.append(f"{line} was refused on every graph, so it was not tested")
    for p in problems:
        print("PROBLEM", p)
    print(f"{compared} comparisons: {len(problems)} problems")
    return bool(problems)


if __name__ == "__main__":
    sys.exit(main())
