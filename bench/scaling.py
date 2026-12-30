#!/usr/bin/env python3
"""Every command must still work on large networks: with four times the vertices and edges it may take a few times
longer, not sixteen times. A method that looks at every pair of vertices gives the right answer on small tests and
never finishes on a real network, so only this test finds it.

A new command has to be listed here, and in `bloodgraph --help`, or the test fails.

usage: scaling.py [--size N]
"""
import argparse, concurrent.futures as cf, os, pathlib, random, re, subprocess, sys, tempfile, time

ROOT = pathlib.Path(__file__).resolve().parent.parent
BG = os.environ.get("BG", str(ROOT / "bloodgraph"))
LIMIT = 20.0
SLOW_ANSWER = 0.4  # seconds: faster than this, the time says nothing about the method

# one or more ways to call each command
CALLS = {
    "degree": ["", "--centrality"], "clustering": ["", "--local", "--average"],
    "pagerank": ["", "--deterministic", "--from 0"], "betweenness": ["--samples 4", "--samples 4 --weighted"],
    "edge-betweenness": ["--samples 4"], "communities": ["", "--algorithm label-prop"], "triangles": ["", "--per-vertex"],
    "neighbors": ["--from 0"], "bfs": ["--from 0"], "dijkstra": ["--from 0"], "shortest-path": ["--from 0 --to 9"],
    "max-flow": ["--from 0 --to 9"], "link-score": ["--from 1 --to 2"], "link-prediction": ["--from 1 --to 2"],
    "diameter": ["--approximate"], "filter": ["--min-degree 3 -o out.bgraph"], "sample": ["--vertices 1000 -o out.bgraph"],
    "export": ["-o out.graphml", "-o out.net", "-o out.dot", "-o out.json", "-o out.csv"],
    "visualize": ["-o out.html"], "plan": ["--algorithm pagerank"], "analyze": ["--algorithms degree,pagerank,kcore"],
}
PLAIN = """info stats hits eigenvector katz constraint strength components strongly-connected has-cycle kcore ktruss
assortativity reciprocity dyad-census triad-census rich-club density spectral-radius powerlaw-fit degree-distribution
edges average-neighbor-degree bipartite transitivity mst articulation bridges conductance coverage modularity-score
robustness efficiency-per-vertex coloring independent-set matching vertex-cover""".split()
# these visit every pair of vertices by definition, or run other commands
EVERY_PAIR = """closeness closeness-weighted harmonic radius center periphery wiener-index eccentricity
average-path-length small-world efficiency reachability layout report""".split()
OTHER = "doctor help import convert generate run benchmark bipartite-projection".split()
# more links than vertices^2 / 1000 on one vertex: these compare all links of a vertex
HUBS = {"constraint", "hits", "spectral-radius"}


def network(d, kind, n):
    r, out = random.Random(3), d / f"{kind}{n}.bgraph"
    links = ((i, i - 1) for i in range(1, n)) if kind == "path" else ((i, 0) for i in range(1, n)) if kind == "star" else (
        (i, r.randrange(i)) for i in range(1, n) for _ in range(5))
    text = d / f"{kind}{n}.csv"
    text.write_text("".join(f"{a},{b}" + (f",{r.randrange(1, 100)}" if kind == "weighted" else "") + "\n" for a, b in links))
    subprocess.run([BG, "import", text, "-o", out, *(["--directed"] if kind == "directed" else []),
                    *([] if kind == "weighted" else ["--simple"])], check=True, capture_output=True)
    return out


def seconds(d, call, g):
    name, *rest = call.split()
    t = time.perf_counter()
    try:
        p = subprocess.run([BG, name, g, *rest], cwd=d, capture_output=True, timeout=LIMIT)
    except subprocess.TimeoutExpired:
        return LIMIT, 0, ""
    return time.perf_counter() - t, p.returncode, p.stderr.decode("utf-8", "replace").strip()


def main():
    a = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    a.add_argument("--size", type=int, default=25000)
    size = a.parse_args().size
    problems = []
    text = subprocess.run([BG, "--help"], capture_output=True, text=True).stdout
    known = set(CALLS) | set(PLAIN) | set(EVERY_PAIR) | set(OTHER)
    source = (ROOT / "main.blood").read_text().split('const COMMANDS: str = "', 1)[1].split('"', 1)[0]
    for name in {line.split()[0] for line in source.splitlines()} - {"scc", "avg-path"}:  # second names
        if name not in known:
            problems.append(f"{name}: not in scaling.py")
        if not re.search(rf"(?<![\w-]){name}(?![\w-])", text):
            problems.append(f"{name}: not in --help")
    calls = [f"{c} {o}".strip() for c, os_ in {**CALLS, **{c: [""] for c in PLAIN}}.items() for o in os_]
    checked = 0
    with tempfile.TemporaryDirectory() as tmp:
        d = pathlib.Path(tmp)
        kinds = ["plain", "directed", "weighted", "path", "star"]
        with cf.ThreadPoolExecutor(min(4, os.cpu_count() or 1)) as ex:
            made = dict(zip([(k, n) for k in kinds for n in (size, 4 * size)],
                            ex.map(lambda x: network(d, *x), [(k, n) for k in kinds for n in (size, 4 * size)])))
        for call in calls:
            ran = False
            for kind in kinds:
                if kind in ("path", "star") and call.split()[0] in HUBS:
                    continue
                small, code, err = seconds(d, call, made[kind, size])
                if small >= LIMIT:
                    problems.append(f"{call} on {kind}: not done in {LIMIT} s with {size} vertices")
                    continue
                if code == 1:
                    continue  # not for this kind of network
                if code:
                    problems.append(f"{call} on {kind}: exit {code}: {err[:120]}")
                    continue
                large, code, err = seconds(d, call, made[kind, 4 * size])
                ran, checked = True, checked + 1
                if code or large >= LIMIT or large > SLOW_ANSWER and large > 9 * small:
                    problems.append(f"{call} on {kind}: {small:.2f} s, then {large:.2f} s with 4 times the network {err[:120]}")
            if not ran:
                problems.append(f"{call}: ran on no network")
    print(f"{checked} timings of {len(calls)} commands, {len(problems)} problems")
    print("\n".join(problems))
    return bool(problems)


if __name__ == "__main__":
    sys.exit(main())
