#!/usr/bin/env python3
"""Run both comparisons on NVIDIA's networks and write bench/results/nx_cugraph.jsonl and gpu_calc.jsonl.

usage: gpu_run.py FOLDER OUT

FOLDER holds netscience, amazon0302, citpatents and livejournal as NAME.d.bgraph and NAME.u.bgraph.
OUT collects the raw output; finished parts are skipped on a rerun. BENCH_PY needs bloodgraph,
BENCH_PY_GPU nx-cugraph. Nothing else should run on the machine. An analysis that crashes or takes
over 5 minutes is noted, and the rest continue in a new process.
"""
import json, os, pathlib, select, subprocess, sys, time

HERE = pathlib.Path(__file__).resolve().parent
RESULTS = HERE / "results"
OURS, GPU = os.environ["BENCH_PY"], os.environ["BENCH_PY_GPU"]
GRAPHS = ["netscience", "amazon0302", "citpatents", "livejournal"]
CALLS = ["pagerank", "pagerank_personalized", "hits", "eigenvector_centrality", "katz_centrality", "out_degree_centrality",
         "betweenness_centrality, k=10", "betweenness_centrality, k=100", "is_weakly_connected",
         "number_weakly_connected_components", "weakly_connected_components", "overall_reciprocity",
         "single_source_shortest_path_length", "descendants", "triangles", "clustering", "average_clustering",
         "transitivity", "core_number", "k_truss", "louvain_communities"]
CALC = ["pagerank", "hits", "eigenvector_centrality", "betweenness_centrality, k=10", "betweenness_centrality, k=100",
        "single_source_shortest_path_length", "weakly_connected_components", "triangles", "core_number", "k_truss, k=5", "louvain_communities"]


def lines(cmd, env):
    """Rows as they appear. Stops when the program ends or is silent for five minutes."""
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, env={**os.environ, **env}, cwd="/")
    left = b""
    while select.select([p.stdout], [], [], 300)[0]:
        got = os.read(p.stdout.fileno(), 65536)
        if not got:
            break
        left += got
        *done, left = left.split(b"\n")
        yield from (json.loads(x) for x in done if x.startswith(b"{"))
    p.kill()
    p.wait()


def collect(path, algos, command, env={}):
    """Rows for all algos. After a crash, the one it was in is noted and the next ones continue."""
    if path.exists():
        return [json.loads(x) for x in open(path)]
    rows, todo = [], list(algos)
    while todo:
        current, seen = todo[0], set()
        for r in lines(command(todo), env):
            if "start" in r:
                current = r["start"]
                continue
            rows.append(r)
            seen.add(r["algo"])
        done = [a for a in todo if a in seen]
        # rows appear when an analysis is finished, or for gpu_calc.py one per setting
        stop = current if current not in seen else None
        rest = [a for a in todo if a not in seen and a != stop]
        if stop is None and not rest:
            break
        if not done or stop:
            rows.append({"algo": stop or todo[0], "error": "stopped or over 5 minutes"})
            rest = [a for a in todo if a not in seen and a != (stop or todo[0])]
        todo = rest
    path.write_text("".join(json.dumps(r) + "\n" for r in rows))
    print(time.strftime("%H:%M:%S"), path.name, len(rows), "rows", flush=True)
    return rows


def main():
    folder, out = pathlib.Path(sys.argv[1]).resolve(), pathlib.Path(sys.argv[2]).resolve()
    out.mkdir(exist_ok=True)
    old = {(r["graph"], r["algo"]): r for r in map(json.loads, open(RESULTS / "nx_cugraph.jsonl"))}
    calls, calc = [], []
    for g in GRAPHS:
        files = [str(folder / f"{g}.{x}.bgraph") for x in "du"]
        pool = collect(out / f"calls-{g}-pool", CALLS, lambda a: [GPU, HERE / "nx_cugraph_worker.py", *files, *a], {"NXCG_POOL_GB": "6"})
        plain = collect(out / f"calls-{g}-plain", CALLS, lambda a: [GPU, HERE / "nx_cugraph_worker.py", *files, *a])
        ours = collect(out / f"calls-{g}-ours", CALLS, lambda a: [OURS, HERE / "nx_cugraph_ours.py", *files, str(os.cpu_count()), *a])
        for a in CALLS:
            best = min(((r["seconds"], gb) for rows, gb in ((pool, 6), (plain, None)) for r in rows if r["algo"] == a and "seconds" in r),
                       default=(None, None), key=lambda x: x[0])
            why = None if best[0] else "; ".join(sorted({r["error"] for r in pool + plain if r["algo"] == a and "error" in r}))
            mine = next((r["seconds"] for r in ours if r["algo"] == a and "seconds" in r), None)
            was = old.get((g, a), {})
            calls.append({"graph": g, "algo": a, "bloodgraph": mine, "nx_cugraph": best[0], "why": why, "published_gpu": was.get("published_gpu"),
                          "published_networkx": was.get("published_networkx"), "memory_pool_gb": best[1]})
        for side, py in (("cugraph", GPU), ("bloodgraph", OURS)):
            for r in collect(out / f"calc-{g}-{side}", CALC, lambda a: [py, HERE / "gpu_calc.py", side, *files, *a]):
                calc.append({"graph": g, **(r if "who" in r else {"algo": r["algo"], "who": side, "seconds": None, "failed": r["error"]})})
    for name, rows in (("nx_cugraph.jsonl", calls), ("gpu_calc.jsonl", calc)):
        (out / name).write_text("".join(json.dumps(r) + "\n" for r in rows))
    print("done: compare", out, "with", RESULTS)


if __name__ == "__main__":
    main()
