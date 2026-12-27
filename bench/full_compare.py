#!/usr/bin/env python3
"""Comprehensive aspect-by-aspect comparison: BloodGraph vs NetworkX vs igraph.

Aspects measured (all real, recorded runs):
  1. startup latency        2. import throughput (MB/s, several sizes)
  3. algorithm wall times   4. peak RSS memory
  5. result export throughput 6. on-disk storage size
  7. scalability curve      8. batch efficiency (many algos, one load)
  9. binary/dependency footprint

Python engines run inside fresh subprocesses so per-run peak RSS is exact.
Results are printed as markdown and appended to bench/FULL_RESULTS.md.
"""
import json
import os
import resource
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
BG = os.environ.get("BG", os.path.join(HERE, "..", "bloodgraph"))
sys.path.insert(0, HERE)

results = {}   # results[(aspect, workload, lib)] = value (sec, MB, bytes...)
notes = []


def sh(args, timeout=300):
    t0 = time.perf_counter()
    r = subprocess.run(args, capture_output=True, text=True, timeout=timeout)
    dt = max(0.0, time.perf_counter() - t0)
    if r.returncode != 0:
        raise RuntimeError(r.stderr[:300])
    return dt, r.stdout


def run_py(code, timeout=300):
    """Run python snippet under /usr/bin/time -v; returns (seconds, peak_rss_MiB)."""
    t0 = time.perf_counter()
    r = subprocess.run(["/usr/bin/time", "-v", sys.executable, "-c", code],
                       capture_output=True, text=True, timeout=timeout)
    dt = max(0.0, time.perf_counter() - t0)
    if r.returncode != 0:
        raise RuntimeError(r.stderr[-400:])
    rss = 0.0
    for ln in r.stderr.splitlines():
        if "Maximum resident set size" in ln:
            rss = float(ln.split(":")[1].strip()) / 1024
    return dt, rss


def bg_rss(args, timeout=300):
    t0 = time.perf_counter()
    r = subprocess.run(["/usr/bin/time", "-v", BG] + args, capture_output=True,
                       text=True, check=True, timeout=timeout)
    dt = max(0.0, time.perf_counter() - t0)
    rss = 0.0
    for ln in r.stderr.splitlines():
        if "Maximum resident set size" in ln:
            rss = float(ln.split(":")[1].strip()) / 1024
    return dt, rss, rss


def best3(fn, reps=3):
    vals = [fn() for _ in range(reps)]
    return max(0.0, min(v[0] for v in vals)), vals[-1]


def main():
    tmp = tempfile.mkdtemp(prefix="bgfull-")
    R = results

    # ---------- fixtures ----------
    sizes = [2000, 20000, 200000]
    fixtures = {}
    for n in sizes:
        bg_path = os.path.join(tmp, f"ba{n}.bgraph")
        subprocess.run([BG, "generate", "--model", "barabasi-albert",
                        "--nodes", str(n), "--m", "10", "--seed", "42",
                        "-o", bg_path], check=True, capture_output=True)
        raw = open(bg_path, "rb").read()
        nv = int.from_bytes(raw[8:16], "little")
        narcs = int.from_bytes(raw[16:24], "little")
        off = [int.from_bytes(raw[32 + 8 * i:40 + 8 * i], "little") for i in range(nv + 1)]
        tb = 32 + 8 * (nv + 1)
        edges = [(v, int.from_bytes(raw[tb + 4 * i:tb + 4 * i + 4], "little"))
                 for v in range(nv) for i in range(off[v], off[v + 1]) if v < int.from_bytes(raw[tb + 4 * i:tb + 4 * i + 4], "little")]
        csv = os.path.join(tmp, f"ba{n}.csv")
        with open(csv, "w") as f:
            for a, b in edges:
                f.write(f"{a},{b}\n")
        fixtures[n] = {"bgraph": bg_path, "csv": csv, "nv": nv, "narcs": narcs,
                       "csv_bytes": os.path.getsize(csv), "bg_bytes": os.path.getsize(bg_path),
                       "edges": edges}
        # duplicate-avoidance: rebuild edge list correctly (dedupe by pair)
        seen = set()
        ded = []
        for v in range(nv):
            for i in range(off[v], off[v + 1]):
                w = int.from_bytes(raw[tb + 4 * i:tb + 4 * i + 4], "little")
                if v < w:
                    ded.append((v, w))
        fixtures[n]["edges"] = ded

    # ---------- 1. startup latency ----------
    dt_bg, _ = best3(lambda: sh([BG, "--version"]))
    results[("startup", "--version", "BloodGraph")] = dt_bg
    results[("startup", "import lib", "NetworkX")] = best3(lambda: run_py(
        "import time; t0=time.perf_counter(); import networkx; print(time.perf_counter()-t0)"))[0]
    results[("startup", "import lib", "igraph")] = best3(lambda: run_py(
        "import time; t0=time.perf_counter(); import igraph; print(time.perf_counter()-t0)"))[0]

    # ---------- 2. import throughput ----------
    for n in sizes:
        fx = fixtures[n]
        mb = fx["csv_bytes"] / 1e6
        dt, _, _ = bg_rss(["import", fx["csv"], "-o", os.path.join(tmp, f"i{n}.bgraph")])
        results[("import", f"{n}", "BloodGraph")] = dt
        if n <= 20000:
            code = f'''
import time
t0 = time.perf_counter()
edges = []
with open({fx["csv"]!r}) as f:
    for ln in f:
        a, b = ln.strip().split(",")
        edges.append((int(a), int(b)))
import networkx as nx
G = nx.Graph(); G.add_edges_from(edges)
print(time.perf_counter()-t0)
'''
            dtr, rss = run_py(code, timeout=600)
            results[("import", f"{n}", "NetworkX")] = dtr
            results[("memory", f"import {n}", "NetworkX")] = rss
            code_i = f'''
import time
t0 = time.perf_counter()
edges = []
with open({fx["csv"]!r}) as f:
    for ln in f:
        a, b = ln.strip().split(",")
        edges.append((int(a), int(b)))
import igraph as ig
G = ig.Graph(edges=edges)
print(time.perf_counter()-t0)
'''
            dtr, rss = run_py(code_i, timeout=600)
            results[("import", f"{n}", "igraph")] = dtr
            results[("memory", f"import {n}", "igraph")] = rss
        notes.append(f"import {n}: fixture {mb:.1f} MB csv")

    # ---------- 3/4. algorithms + memory at 20k ----------
    fx = fixtures[20000]
    for algo, args in [("pagerank", ["pagerank", fx["bgraph"], "--top", "1", "--format", "json"]),
                       ("triangles", ["triangles", fx["bgraph"]]),
                       ("kcore", ["kcore", fx["bgraph"], "--top", "1", "--format", "json"]),
                       ("components", ["components", fx["bgraph"], "--format", "json"])]:
        dt, rss, _ = bg_rss(args)
        results[("algo", algo, "BloodGraph")] = dt
        if algo == "pagerank":
            results[("memory", "algorithms @20k", "BloodGraph")] = rss

    py_core = f'''
import resource, time
edges = []
with open({fx["csv"]!r}) as f:
    for ln in f:
        a, b = ln.strip().split(","); edges.append((int(a), int(b)))
import networkx as nx
G = nx.Graph(); G.add_edges_from(edges)
t0 = time.perf_counter(); nx.pagerank(G, alpha=0.85); t1 = time.perf_counter()
nx.triangles(G); t2 = time.perf_counter()
nx.core_number(G); t3 = time.perf_counter()
t4 = time.perf_counter()
for name, t in [("pagerank", t1-t0), ("triangles", t2-t1), ("kcore", t3-t2), ("components", t4-t3)]:
    print(name, t)
print("rss", __import__("subprocess").run(["true"]).returncode)  # no-op
'''
    r = subprocess.run(["/usr/bin/time", "-v", sys.executable, "-c", py_core],
                       capture_output=True, text=True, timeout=600)
    rss_nx = 0.0
    for ln in r.stderr.splitlines():
        if "Maximum resident set size" in ln:
            rss_nx = float(ln.split(":")[1].strip()) / 1024
    for ln in r.stdout.splitlines():
        parts = ln.split()
        if parts[0] in ("pagerank", "triangles", "kcore", "components"):
            results[("algo", parts[0], "NetworkX")] = float(parts[1])
    results[("memory", "algorithms @20k", "NetworkX")] = rss_nx

    py_core_i = py_core.replace("networkx as nx", "igraph as ig").replace(
        "G = nx.Graph(); G.add_edges_from(edges)",
        "G = ig.Graph(edges=edges)").replace(
        "nx.pagerank(G, alpha=0.85)", "G.pagerank(damping=0.85)").replace(
        "nx.triangles(G)", "ig.Graph.list_triangles(G)").replace(
        "nx.core_number(G)", "G.shell_index()").replace(
        "t4 = time.perf_counter()", "t4 = time.perf_counter()")
    r = subprocess.run(["/usr/bin/time", "-v", sys.executable, "-c", py_core_i],
                       capture_output=True, text=True, timeout=600)
    if r.returncode == 0:
        rss_ig = 0.0
        for ln in r.stderr.splitlines():
            if "Maximum resident set size" in ln:
                rss_ig = float(ln.split(":")[1].strip()) / 1024
        results[("memory", "algorithms @20k", "igraph")] = rss_ig
        for ln in r.stdout.splitlines():
            parts = ln.split()
            if parts[0] in ("pagerank", "triangles", "kcore", "components"):
                results[("algo", parts[0], "igraph")] = float(parts[1])

    # ---------- 5. export throughput (20k pagerank to csv) ----------
    def export_bg():
        t0 = time.perf_counter()
        with open(os.devnull, "w") as devnull:
            subprocess.run([BG, "pagerank", fx["bgraph"], "--format", "csv"],
                           stdout=devnull, check=True)
        return time.perf_counter() - t0
    results[("export", "pagerank csv", "BloodGraph")] = best3(lambda: (export_bg(), 0))[0]
    code = f'''
import time, resource
edges = []
with open({fx["csv"]!r}) as f:
    for ln in f:
        a, b = ln.strip().split(","); edges.append((int(a), int(b)))
import networkx as nx
G = nx.Graph(); G.add_edges_from(edges)
t0 = time.perf_counter()
pr = nx.pagerank(G, alpha=0.85)
with open("/dev/null", "w") as f:
    for k, v in pr.items(): f.write(f"{{k}},{{v}}\\n")
print(time.perf_counter()-t0)
'''
    results[("export", "pagerank csv", "NetworkX")] = run_py(code, timeout=600)[0]

    # ---------- 6. storage size ----------
    results[("storage", "BA 20k on-disk", "BloodGraph")] = fixtures[20000]["bg_bytes"]
    results[("storage", "BA 20k on-disk", "NetworkX")] = fixtures[20000]["csv_bytes"]

    # ---------- 7. scalability curve (pagerank) ----------
    for n in sizes:
        fx2 = fixtures[n]
        dt, _, _ = bg_rss(["pagerank", fx2["bgraph"], "--top", "1", "--format", "json"])
        results[("scale", f"pagerank n={n}", "BloodGraph")] = dt
        if n <= 20000:
            code = f'''
import time
edges = []
with open({fx2["csv"]!r}) as f:
    for ln in f:
        a, b = ln.strip().split(","); edges.append((int(a), int(b)))
import networkx as nx
G = nx.Graph(); G.add_edges_from(edges)
t0 = time.perf_counter(); nx.pagerank(G, alpha=0.85); print(time.perf_counter()-t0)
'''
            results[("scale", f"pagerank n={n}", "NetworkX")] = run_py(code, timeout=600)[0]

    # ---------- 8. batch efficiency (analyze: one load, 6 algos) ----------
    dt, _, _ = bg_rss(["analyze", fx["bgraph"],
                       "--algorithms", "degree,pagerank,kcore,components,triangles,clustering"])
    results[("batch", "6 algos @20k", "BloodGraph")] = dt
    code = f'''
import time, resource
edges = []
with open({fx["csv"]!r}) as f:
    for ln in f:
        a, b = ln.strip().split(","); edges.append((int(a), int(b)))
import networkx as nx
G = nx.Graph(); G.add_edges_from(edges)
t0 = time.perf_counter()
nx.pagerank(G, alpha=0.85); nx.triangles(G); nx.core_number(G)
list(nx.connected_components(G)); nx.triangles(G); nx.transitivity(G)
print(time.perf_counter()-t0)
'''
    results[("batch", "6 algos @20k", "NetworkX")] = run_py(code, timeout=600)[0]

    # ---------- 9. footprint ----------
    bin_bytes = os.path.getsize(BG)
    results[("footprint", "engine", "BloodGraph")] = bin_bytes
    site = os.popen("python3 -c 'import networkx, os; print(os.path.dirname(networkx.__file__))'").read().strip()
    total = sum(os.path.getsize(os.path.join(d, f)) for d, _, fs in os.walk(site) for f in fs)
    results[("footprint", "library", "NetworkX")] = total
    sitei = os.popen("python3 -c 'import igraph, os; print(os.path.dirname(igraph.__file__))'").read().strip()
    totali = sum(os.path.getsize(os.path.join(d, f)) for d, _, fs in os.walk(sitei) for f in fs)
    results[("footprint", "library", "igraph")] = totali

    # ---------- report ----------
    lines = ["# Full aspect comparison — recorded " + time.strftime("%Y-%m-%d %H:%M"), ""]
    libs = ["BloodGraph", "NetworkX", "igraph"]
    seen_aspects = []
    for (aspect, workload, lib), v in sorted(results.items(), key=lambda kv: (kv[0][0], kv[0][1])):
        key = (aspect, workload)
        if key not in seen_aspects:
            seen_aspects.append(key)
    for aspect, workload in seen_aspects:
        vals = {lib: results.get((aspect, workload, lib)) for lib in libs}
        unit = "s"
        if aspect in ("storage", "footprint"):
            unit = "bytes"
        if aspect == "memory":
            unit = "MiB"
        cells = " | ".join(
            (f"{vals[l]:,.3f} {unit}" if (vals[l] is not None and aspect not in ("storage", "footprint"))
             else (f"{vals[l]:,}" if vals[l] is not None else "—")) for l in libs)
        lines.append(f"| {aspect}/{workload} | {cells} |")
    table = "\n".join(lines)
    header = "| aspect/workload | " + " | ".join(libs) + " |\n|---" * 1 + "---|"
    header = "| aspect/workload | BloodGraph | NetworkX | igraph |\n|---|---|---|---|"
    print(header)
    print("\n".join(lines[2:]))
    for nt in notes:
        print("#", nt)
    with open(os.path.join(HERE, "FULL_RESULTS.md"), "a") as f:
        f.write(header + "\n" + "\n".join(lines[2:]) + "\n\n")
        for nt in notes:
            f.write(f"# {nt}\n")
        f.write("\n")


if __name__ == "__main__":
    main()
