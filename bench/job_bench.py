#!/usr/bin/env python3
"""Job-level benchmarks: complete tasks the way a user runs them.

Unlike compare_networkx.py (inner-loop timings), every scenario here times
a whole job: process startup, graph construction, analysis, output. The
library competitors pay for `python3 -c ...` startup and imports, exactly
as they would on a user's machine.

Usage: python3 bench/job_bench.py [cold-start] [jobs-100k] [import-1m] [ladder]
Results print as markdown rows on stdout.
"""
import json
import os
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
BG = os.environ.get("BG", os.path.join(HERE, "..", "bloodgraph"))
PY = sys.executable
TIMEOUT = int(os.environ.get("JOB_TIMEOUT", "900"))


def run(cmd, timeout=TIMEOUT):
    """Run a command under /usr/bin/time -v; return (wall_s, peak_rss_kib, ok)."""
    argv = ["/usr/bin/time", "-v"] + cmd
    t0 = time.perf_counter()
    try:
        p = subprocess.run(argv, capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        return time.perf_counter() - t0, None, False
    wall = time.perf_counter() - t0
    ok = p.returncode == 0
    rss = None
    if ok:
        for line in p.stderr.splitlines():
            if "Maximum resident set size" in line:
                rss = int(line.rsplit(" ", 1)[1])
    return wall, rss, ok


def row(name, tool, wall, rss, ok=True):
    rss_s = f"{rss/1024:.0f} MiB" if rss else "—"
    wall_s = f"{wall:.2f} s" if ok else f"aborted at {wall:.0f} s"
    print(f"| {name} | {tool} | {wall_s} | {rss_s} |")


NX_JOB = r"""
import json, sys, time
import networkx as nx
csv, out = sys.argv[1], sys.argv[2]
t0 = time.perf_counter()
G = nx.read_edgelist(csv, delimiter=",", nodetype=int)
pr = nx.pagerank(G, tol=1e-8, max_iter=200)
top5 = sorted(pr.items(), key=lambda kv: -kv[1])[:5]
comms = nx.community.louvain_communities(G, seed=42)
sizes = sorted((len(c) for c in comms), reverse=True)[:10]
json.dump({"top5_pagerank": top5,
           "community_sizes": sizes,
           "n": G.number_of_nodes(),
           "build_s": time.perf_counter() - t0}, open(out, "w"))
"""

IG_JOB = r"""
import json, sys, time
import igraph as ig
csv, out = sys.argv[1], sys.argv[2]
t0 = time.perf_counter()
g = ig.Graph(edges=[tuple(map(int, l.split(","))) for l in open(csv)])
pr = g.pagerank(damping=0.85)
top5 = sorted(enumerate(pr), key=lambda kv: -kv[1])[:5]
comms = g.community_multilevel()
sizes = sorted(comms.sizes(), reverse=True)[:10]
json.dump({"top5_pagerank": top5,
           "community_sizes": sizes,
           "n": g.vcount(),
           "build_s": time.perf_counter() - t0}, open(out, "w"))
"""


def make_csv(store, csv):
    r = subprocess.run([BG, "export", store, "-o", csv],
                       capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    # drop the header row and any weight column: the library jobs read
    # plain src,dst (bloodgraph's importer skips the header on its own)
    with open(csv) as f, open(csv + ".tmp", "w") as g:
        for i, line in enumerate(f):
            if i == 0 and not line.split(",")[0].strip().lstrip("-").isdigit():
                continue
            parts = line.strip().split(",")
            g.write(",".join(parts[:2]) + "\n")
    os.replace(csv + ".tmp", csv)


def main():
    which = sys.argv[1:] or ["cold-start", "jobs-100k", "import-1m", "ladder"]
    tmp = tempfile.mkdtemp(prefix="bgjob-")
    print(f"# job benchmarks — {time.strftime('%Y-%m-%d')}, 4 vCPU / 7.8 GiB\n")

    if "cold-start" in which:
        w, _, _ = run([BG, "doctor"])
        row("cold start", "bloodgraph doctor", w, 0)
        w, _, _ = run([PY, "-c", "import networkx"])
        row("cold start", "python3 + import networkx", w, 0)
        w, _, _ = run([PY, "-c", "import igraph"])
        row("cold start", "python3 + import igraph", w, 0)
        print()

    if "jobs-100k" in which:
        ba = os.path.join(tmp, "ba100k.bgraph")
        subprocess.run([BG, "generate", "--model", "barabasi-albert", "--nodes",
                        "100000", "--m", "5", "--seed", "42", "-o", ba], check=True)
        csv = os.path.join(tmp, "ba100k.csv")
        make_csv(ba, csv)

        # bloodgraph: import -> run pipeline -> export
        pipe = os.path.join(tmp, "pipe.toml")
        with open(pipe, "w") as f:
            f.write(f'graph = "{os.path.join(tmp, "job.bgraph")}"\n'
                    'format = "json"\ntop = 5\n'
                    'algorithms = ["pagerank", "communities"]\n')
        w1, r1, _ = run([BG, "import", csv, "-o", os.path.join(tmp, "job.bgraph")])
        w2, r2, _ = run([BG, "run", pipe])
        w3, r3, _ = run([BG, "export", os.path.join(tmp, "job.bgraph"), "-o",
                         os.path.join(tmp, "job.graphml")])
        row("job: top-5 pagerank + communities + GraphML export (BA 100k)",
            "bloodgraph CLI", w1 + w2 + w3, max(r1 or 0, r2 or 0, r3 or 0))

        nxjob = os.path.join(tmp, "nxjob.py")
        with open(nxjob, "w") as f:
            f.write(NX_JOB)
        out = os.path.join(tmp, "nx.json")
        w, rss, ok = run([PY, nxjob, csv, out])
        row("job: top-5 pagerank + communities + JSON export (BA 100k)",
            "python3 + networkx", w, rss, ok)

        igjob = os.path.join(tmp, "igjob.py")
        with open(igjob, "w") as f:
            f.write(IG_JOB)
        out = os.path.join(tmp, "ig.json")
        w, rss, ok = run([PY, igjob, csv, out])
        row("job: top-5 pagerank + communities (BA 100k)",
            "python3 + igraph", w, rss, ok)
        print()

    if "import-1m" in which:
        ba = os.path.join(tmp, "ba500k.bgraph")
        subprocess.run([BG, "generate", "--model", "barabasi-albert", "--nodes",
                        "500000", "--m", "2", "--seed", "7", "-o", ba], check=True)
        csv = os.path.join(tmp, "edges1m.csv")
        make_csv(ba, csv)

        w, rss, ok = run([BG, "import", csv, "-o", os.path.join(tmp, "a.bgraph")])
        row("import 1M-edge CSV to native store", "bloodgraph import", w, rss, ok)
        w, rss, ok = run([PY, "-c",
                          f"import networkx as nx; "
                          f"G = nx.read_edgelist('{csv}', delimiter=',', nodetype=int); "
                          f"print(G.number_of_nodes())"])
        row("import 1M-edge CSV to memory", "python3 + networkx", w, rss, ok)
        w, rss, ok = run([PY, "-c",
                          f"import igraph as ig; "
                          f"g = ig.Graph(edges=[tuple(map(int, l.split(','))) "
                          f"for l in open('{csv}')]); print(g.vcount())"])
        row("import 1M-edge CSV to memory", "python3 + igraph", w, rss, ok)
        print()

    if "ladder" in which:
        for n in (100000, 500000, 1000000):
            ba = os.path.join(tmp, f"ba{n}.bgraph")
            subprocess.run([BG, "generate", "--model", "barabasi-albert",
                            "--nodes", str(n), "--m", "5", "--seed", "42",
                            "-o", ba], check=True)
            csv = os.path.join(tmp, f"ba{n}.csv")
            make_csv(ba, csv)
            for algo in ("pagerank", "kcore", "components"):
                w, rss, ok = run([BG, algo, ba, "--top", "5"])
                row(f"{algo} @ BA {n//1000}k", "bloodgraph", w, rss, ok)
            w, rss, ok = run([PY, "-c",
                              f"import networkx as nx, time; "
                              f"t0=time.perf_counter(); "
                              f"G = nx.read_edgelist('{csv}', delimiter=',', nodetype=int); "
                              f"nx.pagerank(G, tol=1e-8, max_iter=200); "
                              f"print(time.perf_counter()-t0)"],
                             timeout=600)
            row(f"pagerank @ BA {n//1000}k (build + compute)",
                "python3 + networkx", w, rss, ok)


if __name__ == "__main__":
    main()
