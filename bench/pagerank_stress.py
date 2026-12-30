#!/usr/bin/env python3
"""PageRank accuracy while other programs fight for the CPU.

Threads that are paused in the middle of a sweep are the hard case for a
parallel PageRank, and an idle machine never shows it. Eight hubs with 25,000
leaves each make the races as bad as they get.

usage: pagerank_stress.py [--seconds 20]
Exits 1 if any run is further than 1e-7 (L1) from the reference.
"""
import argparse, os, subprocess, sys, tempfile, threading, time
import numpy as np
import scipy.sparse as sp

BG = os.environ.get("BG", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "bloodgraph"))
N = 200_000

ap = argparse.ArgumentParser()
ap.add_argument("--seconds", type=float, default=20)
seconds = ap.parse_args().seconds

edges = np.array([(i % 8, i) for i in range(8, N)] + [(a, b) for a in range(8) for b in range(a)])
A = sp.coo_matrix((np.ones(len(edges)), edges.T), shape=(N, N)).tocsr()
A = A + A.T
deg = np.asarray(A.sum(axis=1)).ravel()
want = np.full(N, 1 / N)
for _ in range(300):
    want = 0.15 / N + 0.85 * (A @ (want / deg))

with tempfile.TemporaryDirectory() as tmp:
    text, g = os.path.join(tmp, "g.csv"), os.path.join(tmp, "g.bgraph")
    np.savetxt(text, edges, fmt="%d", delimiter=",")
    subprocess.run([BG, "import", text, "-o", g], check=True, capture_output=True)
    cores, done = os.cpu_count() or 4, threading.Event()

    def noise():
        while not done.is_set():
            subprocess.run([BG, "pagerank", g, "--threads", str(cores), "--top", "1"], capture_output=True)

    rivals = [threading.Thread(target=noise) for _ in range(6)]
    for r in rivals:
        r.start()
    worst, runs, steady, end = 0.0, 0, set(), time.time() + seconds
    try:
        while time.time() < end:
            t = (cores, max(2, cores // 2), 3)[runs % 3]
            mode = ["--deterministic"] * (runs % 2)
            out = subprocess.run([BG, "pagerank", g, *mode, "--threads", str(t), "--top", str(N), "--format", "csv"], check=True, capture_output=True, text=True).stdout
            if mode:
                steady.add(out)
            rows = np.array(out.split("\n", 1)[1].replace(",", " ").split(), float).reshape(N, -1)
            got = np.zeros(N)
            got[rows[:, 0].astype(int)] = rows[:, -1]
            worst, runs = max(worst, np.abs(got - want).sum()), runs + 1
    finally:
        done.set()
        for r in rivals:
            r.join()
print(f"{runs} runs on a busy CPU, worst L1 error {worst:.1e}, {len(steady)} different answer(s) with --deterministic")
sys.exit(worst > 1e-7 or len(steady) != 1)
