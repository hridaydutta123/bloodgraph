#!/usr/bin/env python3
"""Large-graph benchmark: bloodgraph vs igraph, NetworKit, graph-tool,
rustworkx, NetworkX and cuGraph (GPU).

usage: scale_bench.py kernel|job --out results.jsonl GRAPH[=EDGES.tsv] ...

GRAPH is a .bgraph store; every competitor gets exactly that edge set.
Interpreters come from BENCH_PY (default: this one), BENCH_PY_GT (graph-tool)
and BENCH_PY_GPU (cuGraph); a library whose interpreter is missing is skipped.
Rows are appended as JSON lines, and finished rows are skipped on a rerun.

Checks, so no engine is timed on a wrong answer:
  pagerank     L1 distance to a 1e-14 SciPy power iteration
  components   number of components
  kcore        maximum core and sum of core numbers
  triangles    triangle count
  louvain      modularity, computed here, the same way for every engine
"""
import argparse
import json
import os
import re
import signal
import subprocess
import sys
import tempfile
import time

import numpy as np
import scipy.sparse as sp

HERE = os.path.dirname(os.path.abspath(__file__))
BG = os.environ.get("BG", os.path.join(HERE, "..", "bloodgraph"))
WORKER = os.path.join(HERE, "scale_worker.py")
PY = os.environ.get("BENCH_PY", sys.executable)
PYS = {"igraph": PY, "networkit": PY, "rustworkx": PY, "networkx": PY,
       "graph-tool": os.environ.get("BENCH_PY_GT"), "cugraph": os.environ.get("BENCH_PY_GPU")}
ALGOS = ["pagerank", "components", "kcore", "triangles", "louvain", "betweenness"]
UNSUPPORTED = {("graph-tool", "louvain"), ("rustworkx", "louvain"), ("rustworkx", "betweenness")}
PARALLEL = {"bloodgraph", "networkit", "graph-tool", "rustworkx"}
BG_CMD = {"pagerank": ["pagerank"], "components": ["components"], "kcore": ["kcore"],
          "triangles": ["triangles"], "louvain": ["communities"],
          "betweenness": ["betweenness", "--samples", "16"]}
NCPU = os.cpu_count()


class Graph:
    """Reference answers for one store."""

    def __init__(self, path):
        sys.path.insert(0, HERE)
        from scale_worker import load_bgraph
        self.n, s, d = load_bgraph(path)
        self.m = len(s)
        self.a = sp.csr_matrix((np.ones(2 * self.m), (np.r_[s, d], np.r_[d, s])),
                               shape=(self.n, self.n))
        self.deg = np.asarray(self.a.sum(axis=1)).ravel()
        self.s, self.d = s, d
        self.wedges = float((self.deg * (self.deg - 1) / 2).sum())
        self._pr = None

    def pagerank(self):
        if self._pr is None:
            x = np.full(self.n, 1 / self.n)
            inv = np.divide(1.0, self.deg, out=np.zeros(self.n), where=self.deg > 0)
            for _ in range(400):
                y = 0.85 * (self.a @ (x * inv) + x[self.deg == 0].sum() / self.n) + 0.15 / self.n
                e = np.abs(y - x).sum()
                x = y
                if e < 1e-14:
                    break
            self._pr = x
        return self._pr

    def modularity(self, lab):
        _, lab = np.unique(lab, return_inverse=True)
        tot = np.bincount(lab, weights=self.deg) / (2 * self.m)
        return float((lab[self.s] == lab[self.d]).mean() - (tot ** 2).sum())

    def check(self, algo, lib, r):
        if algo == "pagerank":
            # Compare over vertices with edges: cuGraph drops the others, which
            # rescales every rank but leaves their proportions unchanged.
            k = self.deg > 0
            ref = self.pagerank()[k]
            return {"l1_err": float(np.abs(r[k] / r[k].sum() - ref / ref.sum()).sum())}
        if algo == "components":
            return {"components": int(len(np.unique(r)))}
        if algo == "kcore":
            return {"max_core": int(r.max()), "core_sum": int(r.sum())}
        if algo == "louvain":
            return {"modularity": round(self.modularity(r), 5)}
        if algo == "triangles":
            if r.ndim == 0:
                return {"triangles": int(round(float(r) * self.wedges / 3))}
            if lib == "cugraph":
                return {"triangles": int(r.sum()) // 3}
            return {"triangles": int(round((r * self.deg * (self.deg - 1) / 2).sum() / 3))}
        return {}


def env_for(t):
    return dict(os.environ, OMP_NUM_THREADS=str(t), RAYON_NUM_THREADS=str(t), OPENBLAS_NUM_THREADS="1")


def bg_kernel(path, algo, t, g):
    cmd = [BG] + BG_CMD[algo] + [path, "--threads", str(t), "--profile", "--format", "csv"]
    times = []
    for _ in range(3):
        p = subprocess.run(cmd + (["--top", "1"] if algo != "triangles" else []),
                           stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True, check=True)
        times.append(int(re.search(r"compute_us=(\d+)", p.stderr)[1]) / 1e6)
        if sum(times) > 60:
            break
    row = {"compute_s": min(times), "reps": len(times)}
    extra = ["--membership"] if algo == "louvain" else []
    out = subprocess.run(cmd + extra, capture_output=True, text=True, check=True).stdout
    lines = out.strip().split("\n")[1:]
    if algo == "components":
        row["components"] = int(lines[0].split(",")[1])
    elif algo == "triangles":
        row["triangles"] = int(lines[0].split(",")[1])
    else:
        a = np.array([l.split(",") for l in lines])
        r = np.zeros(g.n)
        r[a[:, 0].astype(np.int64)] = a[:, -1].astype(float)
        row.update(g.check(algo, "bloodgraph", r))
    return row


def timed(cmd, t, timeout):
    """(wall_s, peak_rss_mib, stdout) of one cold process."""
    with tempfile.NamedTemporaryFile("r") as f:
        t0 = time.perf_counter()
        p = subprocess.Popen(["/usr/bin/time", "-o", f.name, "-f", "%M"] + cmd, env=env_for(t),
                             stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                             start_new_session=True)
        try:
            out, err = p.communicate(timeout=timeout)
        except subprocess.TimeoutExpired:
            # kill the whole group: killing only `time` would leave the worker
            # running and slow down everything measured after it
            os.killpg(p.pid, signal.SIGKILL)
            p.communicate()
            raise
        wall = time.perf_counter() - t0
        if p.returncode:
            raise RuntimeError((err.strip().split("\n") or ["?"])[-1][:200])
        return wall, int(f.read().split()[-1]) / 1024, out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["kernel", "job"])
    ap.add_argument("graphs", nargs="+")
    ap.add_argument("--out", required=True)
    ap.add_argument("--libs", default="bloodgraph,igraph,networkit,graph-tool,rustworkx,networkx,cugraph")
    ap.add_argument("--algos", default=",".join(ALGOS))
    ap.add_argument("--threads", default=f"1,{NCPU}")
    ap.add_argument("--timeout", type=int, default=600)
    ap.add_argument("--nx-max-edges", type=int, default=6_000_000,
                    help="skip NetworkX and rustworkx above this size")
    a = ap.parse_args()
    done = set()
    if os.path.exists(a.out):
        for line in open(a.out):
            r = json.loads(line)
            done.add((r["mode"], r["graph"], r["algo"], r["lib"], r["threads"]))
    tmp = tempfile.mkdtemp(prefix="bgscale-")
    for spec in a.graphs:
        path, _, text = spec.partition("=")
        name = os.path.basename(path).removesuffix(".bgraph")
        if name == "g":
            name = os.path.basename(os.path.dirname(path))
        g = Graph(path)
        print(f"## {name}: n={g.n:,} edges={g.m:,}", flush=True)
        for algo in a.algos.split(","):
            for lib in a.libs.split(","):
                if (lib, algo) in UNSUPPORTED:
                    continue
                if lib != "bloodgraph" and not PYS[lib]:
                    continue
                for t in ([int(x) for x in a.threads.split(",")] if lib in PARALLEL else [1]):
                    if (a.mode, name, algo, lib, t) in done:
                        continue
                    row = {"mode": a.mode, "graph": name, "n": g.n, "edges": g.m,
                           "algo": algo, "lib": lib, "threads": t}
                    try:
                        if lib in ("networkx", "rustworkx") and g.m > a.nx_max_edges:
                            row["status"] = "skipped: size"
                        elif a.mode == "kernel" and lib == "bloodgraph":
                            row.update(bg_kernel(path, algo, t, g))
                        elif a.mode == "kernel":
                            npy = os.path.join(tmp, "r.npy")
                            _, _, out = timed([PYS[lib], WORKER, "kernel", lib, path, algo, str(t), npy],
                                              t, a.timeout)
                            row.update(json.loads(out.strip().split("\n")[-1]))
                            row.update(g.check(algo, lib, np.load(npy)))
                        elif lib == "bloodgraph":
                            store = os.path.join(tmp, "s.bgraph")
                            w1, r1, _ = timed([BG, "import", text, "-o", store, "--threads", str(t)],
                                              t, a.timeout)
                            w2, r2, _ = timed([BG] + BG_CMD[algo] + [store, "--threads", str(t), "--top", "5"],
                                              t, a.timeout)
                            row.update(wall_s=w1 + w2, rss_mib=max(r1, r2), rerun_s=w2)
                        else:
                            w, r, _ = timed([PYS[lib], WORKER, "job", lib, text, algo, str(t)], t, a.timeout)
                            row.update(wall_s=w, rss_mib=r)
                        row.setdefault("status", "ok")
                    except subprocess.TimeoutExpired:
                        row["status"] = f"timeout {a.timeout}s"
                    except Exception as e:  # recorded, never hidden
                        row["status"] = f"error: {e}"[:240]
                    with open(a.out, "a") as f:
                        f.write(json.dumps(row) + "\n")
                    print(json.dumps({k: v for k, v in row.items()
                                      if k not in ("mode", "graph", "n", "edges")}), flush=True)


if __name__ == "__main__":
    main()
