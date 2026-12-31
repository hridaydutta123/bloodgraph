"""MkDocs hooks for the documentation site.

- The page band (overrides/main.html) shows the title, so the first <h1> is
  removed from the page body.
- `<!-- bench:NAME ARG -->` markers become charts and tables drawn from
  bench/results/, so the pages cannot drift from the published measurements.
"""
import html as h
import json
import math
import os
import re
import statistics
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gallery  # noqa: E402

RESULTS = os.path.join(os.path.dirname(__file__), "..", "bench", "results")
ENGINES = [("bloodgraph", "bloodgraph"), ("networkit", "NetworKit"), ("graph-tool", "graph-tool"),
           ("igraph", "igraph"), ("rustworkx", "rustworkx"), ("networkx", "NetworkX"),
           ("cugraph", "cuGraph (GPU)")]
NAME = dict(ENGINES)
CPU = [k for k, _ in ENGINES if k not in ("bloodgraph", "cugraph")]
HOME = ["bloodgraph", "networkit", "graph-tool", "igraph", "cugraph"]
ALGOS = [("pagerank", "PageRank"), ("components", "Components"), ("kcore", "k-core"),
         ("triangles", "Triangles"), ("louvain", "Louvain"), ("betweenness", "Betweenness")]
SNAP = "https://snap.stanford.edu/data/"
# id: (name, group, what it is, source)
DATASETS = {
    "youtube": ("YouTube", "social", "Friendships between YouTube users", SNAP + "com-Youtube.html"),
    "livejournal": ("LiveJournal", "social", "Friendships in a blogging community", SNAP + "com-LiveJournal.html"),
    "orkut": ("Orkut", "social", "Friendships in a social network", SNAP + "com-Orkut.html"),
    "ba1m": ("Barabási–Albert 1M", "synthetic", "Scale-free: a few hubs, many small vertices", None),
    "grid1m": ("Grid 1000 × 1000", "synthetic", "Flat mesh, like a road map or a sensor field", None),
    "dblp": ("DBLP", "heldout", "Co-authorship in computer science", SNAP + "com-DBLP.html"),
    "amazon": ("Amazon", "heldout", "Products bought together", SNAP + "com-Amazon.html"),
    "roadca": ("California roads", "heldout", "Road intersections and segments", SNAP + "roadNet-CA.html"),
    "webgoogle": ("Google web", "heldout", "Links between web pages", SNAP + "web-Google.html"),
    "pokec": ("Pokec", "heldout", "Friendships in a Slovak social network", SNAP + "soc-Pokec.html"),
    "patents": ("US patents", "heldout", "Citations between patents", SNAP + "cit-Patents.html"),
}
GROUPS = {"social": "Social network", "synthetic": "Synthetic", "heldout": "Real-world"}


def load(name):
    path = os.path.join(RESULTS, name)
    if not os.path.exists(path):
        return []
    with open(path) as f:
        return [json.loads(line) for line in f if line.strip()]


KERNEL = load("scale_kernel.jsonl") + load("heldout_kernel.jsonl")
JOBS = load("scale_job.jsonl")
NX = load("nx_cugraph.jsonl")  # NVIDIA's nx-cugraph benchmark: whole Python calls
LIMIT = 1e-6  # largest error allowed in PageRank, HITS and eigenvector


def calc_rows():
    """The same networks, calculation only: each side's fastest run that is accurate enough."""
    runs, out = load("gpu_calc.jsonl"), []
    for g, a in dict.fromkeys((r["graph"], r["algo"]) for r in runs):
        t, why = {}, None
        for who in ("bloodgraph", "cugraph"):
            mine = [r for r in runs if (r["graph"], r["algo"], r["who"]) == (g, a, who)]
            good = [r["seconds"] for r in mine if r["seconds"] is not None and r.get("error", 0) is not None and r.get("error", 0) <= LIMIT]
            t[who] = min(good) if good else None
            if who == "cugraph" and not good:
                why = "out of memory" if any("alloc" in r.get("failed", "") for r in mine) else "not accurate"
        out.append({"graph": g, "algo": a, "bloodgraph": t["bloodgraph"], "nx_cugraph": t["cugraph"], "why": why})
    return out


CALC = calc_rows()
PRESENT = [g for g in DATASETS if any(r["graph"] == g for r in KERNEL)]


def rows(graph, algo, lib):
    return [r for r in KERNEL if (r["graph"], r["algo"], r["lib"]) == (graph, algo, lib)]


def best(graph, algo, lib, threads=None):
    ok = [r for r in rows(graph, algo, lib)
          if r["status"] == "ok" and (threads is None or r["threads"] == threads)]
    return min(ok, key=lambda r: r["compute_s"]) if ok else None


def missing(graph, algo, lib):
    if lib == "rustworkx" and algo in ("louvain", "betweenness"):
        return "n/a"  # no matching function
    got = rows(graph, algo, lib)
    status = got[0]["status"] if got else ""
    return ("over 300 s" if status.startswith("timeout") else
            "out of memory" if lib == "cugraph" and status.startswith("error") else
            "not run" if status.startswith("skipped") or (not got and lib in ("rustworkx", "networkx")) else
            "n/a")


def seconds(x):
    if x < 0.1:
        return f"{x * 1000:.0f} ms" if x >= 0.0095 else f"{x * 1000:.1f} ms"
    return f"{x:.2f} s" if x < 10 else f"{x:.1f} s" if x < 100 else f"{x:,.0f} s"


def times(x):
    return f"{x:.2f}×" if x < 1.095 else f"{x:.1f}×" if x < 10 else f"{x:,.0f}×"


def big(n):
    return f"{n / 1e6:.1f}M" if n >= 1e6 else f"{n / 1e3:.0f}K"


def bars(title, items, fmt):
    """One panel of horizontal bars on a linear scale. items: (lib, value or None, note)."""
    top = max(v for _, v, _ in items if v is not None)
    out = [f'<div class="bench-panel"><h3>{title}</h3>']
    ours = next(v for k, v, _ in items if k == "bloodgraph")
    for lib, v, note in items:
        us = " is-us" if lib == "bloodgraph" else ""
        if v is None:
            out.append(f'<div class="bench-row"><span class="who">{NAME[lib]}</span>'
                       f'<span class="track"></span><span class="val">{note}</span></div>')
            continue
        tip = f"{NAME[lib]}: {fmt(v)}" + ("" if us else f", {times(v / ours)} bloodgraph")
        out.append(f'<div class="bench-row{us}" title="{h.escape(tip)}"><span class="who">{NAME[lib]}</span>'
                   f'<span class="track"><span class="fill" style="width:{100 * v / top:.2f}%"></span></span>'
                   f'<span class="val">{fmt(v)}</span></div>')
    return "".join(out) + "</div>"


def chart(graph="livejournal"):
    """Landing page: six bar panels for one graph."""
    out = []
    for algo, title in ALGOS:
        items = []
        for lib in HOME:
            b = best(graph, algo, lib)
            items.append((lib, b["compute_s"] if b else None, "n/a"))
        out.append(bars(title, items, seconds))
    return '<div class="bench">' + "".join(out) + "</div>"


def ratios(rivals, threads=None):
    """How many times faster BloodGraph is than the best rival, for every dataset and algorithm."""
    out = []
    for g in PRESENT:
        for a, _ in ALGOS:
            mine = best(g, a, "bloodgraph", threads)
            other = [b["compute_s"] for b in (best(g, a, l, threads if l != "cugraph" else None) for l in rivals) if b]
            if mine and other:
                out.append(min(other) / mine["compute_s"])
    return out


def won(xs):
    return sum(x > 1 for x in xs)


def summary():
    """CPU page: the headline numbers."""
    many, one = ratios(CPU), ratios(CPU, 1)
    cells = [(f"{won(many)}/{len(many)}", "tests won, best thread count each"),
             (f"{won(one)}/{len(one)}", "tests won, one thread each"),
             (times(statistics.median(many)), "faster than the best rival, median test"),
             (big(max(r["edges"] for r in KERNEL)).replace(".2M", "M"), "edges in the largest graph")]
    return '<div class="kpis">' + "".join(
        f'<div class="stat"><span class="n">{n}</span><span class="l">{l}</span></div>' for n, l in cells) + "</div>"


def score():
    """Overview: one card per comparison, linked to its page."""
    cpu, gpu = ratios(CPU), ratios(["cugraph"])
    cards = [("cpu/", "CPU libraries", "NetworKit, graph-tool, igraph, rustworkx, NetworkX", won(cpu), 0, len(cpu) - won(cpu)),
             ("gpu/#our-networks", "NVIDIA cuGraph", "Our networks, calculation only", won(gpu), 0, len(gpu) - won(gpu)),
             ("gpu/#calculation-only", "NVIDIA cuGraph", "NVIDIA's networks, calculation only", *tally(CALC)),
             ("gpu/#whole-python-calls", "NVIDIA nx-cugraph", "NVIDIA's networks, whole Python calls", *tally(NX))]
    out = []
    for url, name, what, w, t, l in cards:
        parts = [(w, "s-win", "BloodGraph faster"), (t, "s-level", "level"), (l, "s-lose", "GPU faster")]
        bar = "".join(f'<i class="{c}" style="flex:{n}"></i>' for n, c, _ in parts if n)
        key = "".join(f'<span><i class="{c}"></i>{n} {k}</span>' for n, c, k in parts if n)
        out.append(f'<a href="{url}"><strong>{name}</strong><small>{what}</small>'
                   f'<span class="n">{w} of {w + t + l}</span><span class="score-bar">{bar}</span>'
                   f'<span class="score-key">{key}</span></a>')
    return '<div class="score">' + "".join(out) + "</div>"


STEPS = [1.5, 3, 10, 30]


def grid(which):
    """Speedup grid: datasets by algorithms."""
    rivals = ["cugraph"] if which == "gpu" else CPU
    out = ['<div class="heat-wrap"><table class="heat"><thead><tr><th scope="col">Dataset</th>'
           + "".join(f'<th scope="col">{t}</th>' for _, t in ALGOS) + "</tr></thead><tbody>"]
    for g in PRESENT:
        out.append(f'<tr><th scope="row">{DATASETS[g][0]}</th>')
        for a, title in ALGOS:
            mine = best(g, a, "bloodgraph")
            other = [b for b in (best(g, a, l) for l in rivals) if b]
            if not other:
                out.append(f'<td class="h-none">{missing(g, a, rivals[0])}</td>')
                continue
            o = min(other, key=lambda r: r["compute_s"])
            x = o["compute_s"] / mine["compute_s"]
            step = "h-tie" if 0.95 <= round(x, 2) <= 1.05 else "h-loss" if x < 1 else f"h{sum(x >= s for s in STEPS)}"
            tip = (f"{title} on {DATASETS[g][0]}: bloodgraph {seconds(mine['compute_s'])}, "
                   f"{NAME[o['lib']]} {seconds(o['compute_s'])}")
            out.append(f'<td class="{step}" title="{h.escape(tip)}">{times(x)}</td>')
        out.append("</tr>")
    key = [("h0", "up to 1.5×"), ("h1", "1.5–3×"), ("h2", "3–10×"), ("h3", "10–30×"), ("h4", "over 30×"),
           ("h-tie", "tie (within 5%)"), ("h-loss", "slower")]
    used = "".join(out)
    legend = "".join(f'<span><i class="{c}"></i>{t}</span>' for c, t in key if f'"{c}"' in used)
    return used + f'</tbody></table></div><div class="heat-key">{legend}</div>'


def datasets():
    out = ["<table><thead><tr><th>Dataset</th><th>What it is</th><th>Type</th>"
           '<th style="text-align:right">Vertices</th><th style="text-align:right">Edges</th></tr></thead><tbody>']
    for g in PRESENT:
        name, group, what, url = DATASETS[g]
        r = next(r for r in KERNEL if r["graph"] == g)
        link = f'<a href="{url}">{name}</a>' if url else name
        out.append(f"<tr><td>{link}</td><td>{what}</td><td>{GROUPS[group]}</td>"
                   f'<td style="text-align:right">{r["n"]:,}</td><td style="text-align:right">{r["edges"]:,}</td></tr>')
    return "".join(out) + "</tbody></table>"


LO, HI = -3.1, 2.7  # log10 seconds: just under 1 ms to 500 s
TICKS = [(-3, "1 ms"), (-2, "10 ms"), (-1, "0.1 s"), (0, "1 s"), (1, "10 s"), (2, "100 s")]


def at(x):
    return 100 * (min(max(math.log10(x), LO), HI) - LO) / (HI - LO)


def dots(graph, engines):
    """Dot plot on one log axis, shared by every panel on the page."""
    lines = "".join(f'<i style="left:{100 * (e - LO) / (HI - LO):.2f}%"></i>' for e, _ in TICKS)
    axis = "".join(f'<b style="left:{100 * (e - LO) / (HI - LO):.2f}%">{t}</b>' for e, t in TICKS)
    out = ['<div class="dots">']
    for a, title in ALGOS:
        out.append(f'<div class="bench-panel"><h3>{title}</h3>')
        mine = best(graph, a, "bloodgraph")["compute_s"]
        for lib, name in engines:
            b = best(graph, a, lib)
            us = " is-us" if lib == "bloodgraph" else ""
            if b:
                t = b["compute_s"]
                n = b["threads"]
                how = "GPU" if lib == "cugraph" else f"{n} thread{'s' if n > 1 else ''}"
                tip = f"{name}: {seconds(t)}, {how}" + ("" if us else f", {times(t / mine)} bloodgraph's time")
                mark, val = f'<em style="left:{at(t):.2f}%"></em>', seconds(t)
            else:
                tip, mark, val = f"{name}: {missing(graph, a, lib)}", "", missing(graph, a, lib)
            out.append(f'<div class="dot-row{us}" title="{h.escape(tip)}"><span class="who">{name}</span>'
                       f'<span class="lane">{lines}{mark}</span><span class="val">{val}</span></div>')
        out.append(f'<div class="dot-row dot-axis"><span></span><span class="lane">{axis}</span><span></span></div></div>')
    return "".join(out) + "</div>"


def table(graph, engines, threads=None):
    out = ["<table><thead><tr><th>Algorithm</th>"
           + "".join(f'<th style="text-align:right">{n}</th>' for _, n in engines) + "</tr></thead><tbody>"]
    for a, title in ALGOS:
        got = {l: best(graph, a, l, threads if l != "cugraph" else None) for l, _ in engines}
        low = min(b["compute_s"] for b in got.values() if b)
        cells = []
        for l, _ in engines:
            b = got[l]
            s = seconds(b["compute_s"]) if b else missing(graph, a, l)
            if b and a == "louvain":
                s += f'<br><small>Q {b["modularity"]:.3f}</small>'
            if b and b["compute_s"] == low:
                s = f"<strong>{s}</strong>"
            cells.append(f'<td style="text-align:right">{s}</td>')
        out.append(f"<tr><td>{title}</td>{''.join(cells)}</tr>")
    return "".join(out) + "</tbody></table>"


NO_GPU = [e for e in ENGINES if e[0] != "cugraph"]


def fold(graph, note, body, is_open=False):
    """One collapsible dataset panel."""
    r = next(r for r in KERNEL if r["graph"] == graph)
    return (f'<details class="set"{" open" if is_open else ""}><summary><span class="set-name">{DATASETS[graph][0]}</span>'
            f'<span class="set-meta">{big(r["n"])} vertices, {big(r["edges"])} edges</span>'
            f'<span class="set-won">{note}</span></summary><div class="set-body">{body}</div></details>')


def panels(group):
    """CPU page: every engine, one panel per dataset."""
    out = []
    for g in PRESENT:
        if DATASETS[g][1] == group:
            xs = [min(b["compute_s"] for b in (best(g, a, l) for l in CPU) if b) / best(g, a, "bloodgraph")["compute_s"]
                  for a, _ in ALGOS]
            out.append(fold(g, f"{times(min(xs))} to {times(max(xs))} faster", dots(g, NO_GPU) + table(g, NO_GPU), g == "livejournal"))
    return "".join(out)


def versus():
    """GPU page: BloodGraph and cuGraph, one panel per dataset."""
    two = [e for e in ENGINES if e[0] in ("bloodgraph", "cugraph")]
    out = []
    for g in PRESENT:
        pairs = [(best(g, a, "bloodgraph"), best(g, a, "cugraph")) for a, _ in ALGOS]
        pairs = [(m, o) for m, o in pairs if o]
        note = f"faster in {sum(m['compute_s'] < o['compute_s'] for m, o in pairs)} of {len(pairs)}" if pairs else "does not fit on the GPU"
        out.append(fold(g, note, table(g, two)))
    return "".join(out)


def single():
    return "".join(fold(g, "", table(g, NO_GPU, 1)) for g in PRESENT if best(g, "pagerank", "bloodgraph", 1))


TIE = 1.1  # nx-cugraph benchmark: closer than 10% counts as level
NX_GRAPHS = [("netscience", "netscience", "5.5K edges"), ("amazon0302", "amazon0302", "1.2M edges"),
             ("citpatents", "cit-Patents", "16.5M edges"), ("livejournal", "soc-LiveJournal1", "68.5M edges")]
NX_NAMES = {
    "pagerank": "PageRank", "pagerank_personalized": "Personalized<br>PageRank", "hits": "HITS", "eigenvector_centrality": "Eigenvector", "katz_centrality": "Katz",
    "out_degree_centrality": "Out-degree", "betweenness_centrality, k=10": "Betweenness, k=10",
    "betweenness_centrality, k=100": "Betweenness, k=100", "is_weakly_connected": "Is it connected?",
    "number_weakly_connected_components": "Component count", "weakly_connected_components": "Components",
    "overall_reciprocity": "Reciprocity", "single_source_shortest_path_length": "Distances from one",
    "descendants": "Descendants", "k_truss": "k-truss, k=2", "k_truss, k=5": "k-truss, k=5", "triangles": "Triangles", "clustering": "Clustering",
    "average_clustering": "Average clustering", "transitivity": "Transitivity", "core_number": "k-core",
    "louvain_communities": "Louvain"}


def nx_verdict(r):
    """GPU time over BloodGraph's, or None where the two cannot be compared."""
    if r["bloodgraph"] is None or r["nx_cugraph"] is None or r["algo"] == "katz_centrality":
        return None  # Katz: each side picks its own alpha
    return r["nx_cugraph"] / r["bloodgraph"]


def nx_level(x):
    return 1 / TIE < x < TIE


def tally(rows):
    """[BloodGraph faster, level, GPU faster]"""
    n = [0, 0, 0]
    for x in filter(None, map(nx_verdict, rows)):
        n[1 if nx_level(x) else 0 if x > 1 else 2] += 1
    return n


def count_won(which, i):
    """One number of a tally, for use in a sentence."""
    return str(tally(CALC if which == "calc" else NX)[int(i)])


def nx_time(s):
    return ("–" if s is None else f"{s * 1e6:.0f} µs" if s < 1e-3 else f"{s * 1000:.1f} ms" if s < 0.1 else
            f"{s:.2f} s" if s < 100 else f"{s:,.0f} s")


def nxgrid(which="calls"):
    """NVIDIA's networks in one table: algorithms by graphs."""
    rows, lib = (CALC, "cuGraph") if which == "calc" else (NX, "nx-cugraph")
    out = ['<div class="heat-wrap"><table class="heat heat-nx"><thead><tr><th scope="col">Analysis</th>'
           + "".join(f'<th scope="col">{n}<br><small>{size}</small></th>' for _, n, size in NX_GRAPHS) + "</tr></thead><tbody>"]
    for a, name in NX_NAMES.items():
        if not any(r["algo"] == a for r in rows):
            continue
        out.append(f'<tr><th scope="row">{name}</th>')
        for g, graph, _ in NX_GRAPHS:
            r = next((r for r in rows if (r["graph"], r["algo"]) == (g, a)), None)
            x = nx_verdict(r) if r else None
            if x is None:
                why = "not applicable" if not r else "no clear answer" if a == "eigenvector_centrality" else "not compared" if r["nx_cugraph"] is not None else "GPU " + r["why"]
                out.append(f'<td class="h-none">{why}</td>')
                continue
            tip = f'{a} on {graph}: bloodgraph {nx_time(r["bloodgraph"])}, {lib} {nx_time(r["nx_cugraph"])}'
            step, label = (("h-tie", "level") if nx_level(x) else ("h-loss", f"GPU {times(1 / x)}") if x < 1 else
                           (f"h{sum(x >= s for s in STEPS)}", times(x)))
            out.append(f'<td class="{step}" title="{h.escape(tip)}">{label}</td>')
        out.append("</tr>")
    return "".join(out) + ('</tbody></table></div><div class="heat-key"><span><i class="h1"></i>BloodGraph faster (darker: by more)</span>'
                           '<span><i class="h-tie"></i>level (within 10%)</span><span><i class="h-loss"></i>GPU faster</span></div>')


def calctable():
    """Every calculation-only time."""
    out = []
    for g, graph, size in reversed(NX_GRAPHS):
        mine = [r for r in CALC if r["graph"] == g]
        body = []
        for r in mine:
            x = nx_verdict(r)
            a, b = (nx_time(r["bloodgraph"]) if r["bloodgraph"] is not None else "not accurate",
                    nx_time(r["nx_cugraph"]) if r["nx_cugraph"] is not None else r["why"])
            if r["bloodgraph"] is None and r["nx_cugraph"] is None:
                a = b = "no clear answer"
            elif x is not None and not nx_level(x):
                a, b = (f"<strong>{a}</strong>", b) if x > 1 else (a, f"<strong>{b}</strong>")
            body.append(f'<tr><td>{NX_NAMES[r["algo"]]}</td><td style="text-align:right">{a}</td><td style="text-align:right">{b}</td></tr>')
        n = tally(mine)
        out.append(f'<details class="set"><summary><span class="set-name">{graph}</span><span class="set-meta">{size}</span>'
                   f'<span class="set-won">BloodGraph {n[0]}, level {n[1]}, GPU {n[2]}</span></summary><div class="set-body">'
                   '<table><thead><tr><th>Analysis</th><th style="text-align:right">BloodGraph, CPU</th>'
                   f'<th style="text-align:right">cuGraph, RTX 4060</th></tr></thead><tbody>{"".join(body)}</tbody></table></div></details>')
    return "".join(out)


def nxtables():
    out = []
    for g, graph, size in reversed(NX_GRAPHS):
        body = ["<table><thead><tr><th>Function</th>" + "".join(f'<th style="text-align:right">{t}</th>' for t in (
            "BloodGraph, CPU", "nx-cugraph, RTX 4060", "NVIDIA's page, RTX 3090", "NVIDIA's page, NetworkX")) + "</tr></thead><tbody>"]
        n = [0, 0, 0]
        for r in (r for r in NX if r["graph"] == g):
            x = nx_verdict(r)
            mine, gpu = nx_time(r["bloodgraph"]), nx_time(r["nx_cugraph"]) if r["nx_cugraph"] is not None else r["why"]
            if x is not None:
                n[1 if nx_level(x) else 0 if x > 1 else 2] += 1
                if not nx_level(x):
                    mine, gpu = (f"<strong>{mine}</strong>", gpu) if x > 1 else (mine, f"<strong>{gpu}</strong>")
            body.append(f"<tr><td>{r['algo']}</td>" + "".join(f'<td style="text-align:right">{c}</td>' for c in (
                mine, gpu, nx_time(r["published_gpu"]), nx_time(r["published_networkx"]))) + "</tr>")
        out.append(f'<details class="set"><summary><span class="set-name">{graph}</span><span class="set-meta">{size}</span>'
                   f'<span class="set-won">BloodGraph {n[0]}, level {n[1]}, GPU {n[2]}</span></summary>'
                   f'<div class="set-body">{"".join(body)}</tbody></table></div></details>')
    return "".join(out)


def scaling(graph):
    """Time against threads, one small line chart per algorithm."""
    libs = [("bloodgraph", "s-us"), ("networkit", "s-a"), ("graph-tool", "s-b")]
    W, H, L, R, T, B = 300, 170, 44, 10, 10, 24
    out = ['<div class="scale-key"><span><i class="s-us"></i>bloodgraph</span><span><i class="s-a"></i>NetworKit</span>'
           '<span><i class="s-b"></i>graph-tool</span></div><div class="dots">']
    for a, title in ALGOS:
        series = []
        for lib, cls in libs:
            pts = {}
            for r in rows(graph, a, lib):
                if r["status"] == "ok":
                    pts[r["threads"]] = r["compute_s"]
            if len(pts) > 1:
                series.append((lib, cls, sorted(pts.items())))
        vals = [math.log10(v) for _, _, p in series for _, v in p]
        lo, hi = math.floor(min(vals)), math.ceil(max(vals))

        def x(t):
            return L + (W - L - R) * (t - 1) / 27

        def y(v):
            return T + (H - T - B) * (hi - math.log10(v)) / (hi - lo)
        svg = [f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="{title}: time against threads">']
        for e in range(lo, hi + 1):
            v = 10.0 ** e
            lab = f"{v * 1000:.0f} ms" if e < -1 else f"{v:g} s"
            svg.append(f'<line class="g" x1="{L}" x2="{W - R}" y1="{y(v):.1f}" y2="{y(v):.1f}"/>'
                       f'<text x="{L - 6}" y="{y(v) + 3.5:.1f}" text-anchor="end">{lab}</text>')
        for t in (1, 8, 16, 28):
            svg.append(f'<text x="{x(t):.1f}" y="{H - 6}" text-anchor="middle">{t}</text>')
        for lib, cls, pts in reversed(series):
            d = " ".join(f"{x(t):.1f},{y(v):.1f}" for t, v in pts)
            svg.append(f'<polyline class="{cls}" points="{d}"/>')
            for t, v in pts:
                svg.append(f'<g class="{cls}"><circle cx="{x(t):.1f}" cy="{y(v):.1f}" r="4"/>'
                           f'<circle class="hit" cx="{x(t):.1f}" cy="{y(v):.1f}" r="12"><title>{NAME[lib]}, {t} '
                           f'thread{"s" if t > 1 else ""}: {seconds(v)}</title></circle></g>')
        ours = dict(series[0][2])
        gain = ours[1] / min(ours.values())
        out.append(f'<div class="bench-panel"><h3>{title}</h3><p class="note">bloodgraph gains {times(gain)} from threads</p>'
                   + "".join(svg) + "</svg></div>")
    return "".join(out) + "</div>"


def jobs(graph, kind):
    out = []
    for a, title in ALGOS[:2] + ALGOS[3:4]:
        got = {r["lib"]: r for r in JOBS if (r["graph"], r["algo"]) == (graph, a) and r["status"] == "ok"}
        libs = [l for l, _ in ENGINES if l in got and l in ["bloodgraph"] + (["cugraph"] if kind == "gpu" else CPU)]
        out.append(bars(f"{title}: time", [(l, got[l]["wall_s"], "") for l in libs], seconds))
        out.append(bars(f"{title}: peak memory", [(l, got[l]["rss_mib"], "") for l in libs],
                        lambda v: f"{v / 1024:.1f} GiB" if v >= 1024 else f"{v:.0f} MiB"))
    return '<div class="bench bench-2">' + "".join(out) + "</div>"


MAKE = {f.__name__: f for f in (chart, summary, score, grid, datasets, panels, versus, single, scaling, jobs,
                                nxgrid, nxtables, calctable)} | {"won": count_won}
# the use-case markers are added at the end of this file


def figure_card(name, title, text, code):
    """One example: the figure, what it is for, its files, and the code that made it."""
    at = f"img/gallery/{name}"
    return (f'<div class="fig-card" markdown>\n\n### {title} {{ #{name} }}\n\n{text}\n\n'
            f'![{title}]({at}.svg#only-light){{ loading=lazy }}\n![{title}]({at}-dark.svg#only-dark){{ loading=lazy }}\n\n'
            f'??? note "Code"\n\n    ```python\n    import bloodgraph as bg\n\n' + "".join(f"    {l}\n" for l in code.replace("{}", name + ".pdf").split("\n"))
            + f'    ```\n\n<p class="fig-files"><a href="../{at}.pdf" download>PDF</a><a href="../{at}.svg" download>SVG</a></p>\n\n</div>\n')


INLINE = ("number", "seconds", "speedup")


def on_page_markdown(md, page, config, files):
    # Inline numbers must be put in before the markdown is rendered: a comment alone on a line
    # would otherwise become a paragraph of its own.
    md = re.sub(r"<!-- uc:(number|seconds|speedup)([\w\-. ]*) -->",
                lambda m: UC_MAKE[m[1]](*m[2].split()), md)
    if "<!-- gallery -->" not in md:
        return md
    out = []
    for title, text, items in gallery.GROUPS:
        out.append(f"## {title}\n\n{text}\n\n<div class=\"fig-grid\" markdown>\n\n"
                   + "\n".join(figure_card(n, t, x, f"{load}\n{draw}") for n, t, x, load, draw in items) + "\n</div>\n")
    return md.replace("<!-- gallery -->", "\n".join(out)).replace(
        "<!-- gallery panel -->", '<div class="fig-wide" markdown>\n\n' + figure_card("panel", "Four figures in one file", "Lettered and aligned, at the width of a page.", gallery.PANEL) + "\n</div>")


def on_page_content(html, page, config, files):
    html = re.sub(r"<!-- bench:(\w+)([\w ]*) -->", lambda m: MAKE[m[1]](*m[2].split()), html)
    html = re.sub(r"<!-- uc:(\w+)([\w\-. ]*) -->",
                  lambda m: "" if m[1] in INLINE else UC_MAKE[m[1]](*m[2].split()), html)
    if not page.meta.get("template"):
        html = re.sub(r"<h1[^>]*>.*?</h1>", "", html, count=1, flags=re.S)
    return html


def on_post_build(config):
    """Keep the old address of the GPU page working."""
    old = os.path.join(config["site_dir"], "nx-cugraph")
    os.makedirs(old, exist_ok=True)
    with open(os.path.join(old, "index.html"), "w") as f:
        f.write('<!doctype html><meta charset="utf-8"><title>Moved</title>'
                '<link rel="canonical" href="../benchmarks/gpu/"><meta http-equiv="refresh" content="0; url=../benchmarks/gpu/#nvidias-networks">'
                '<a href="../benchmarks/gpu/#nvidias-networks">This page has moved.</a>')


# ---------------------------------------------------------------- use cases
# bench/results/usecases.jsonl holds every measurement of the case studies. These markers put
# them on the page, so a page can never claim a number that was not measured.
UC = load("usecases.jsonl")
UC_TOOLS = [("bloodgraph", "BloodGraph"), ("igraph", "igraph"), ("networkit", "NetworKit"),
            ("networkx", "NetworkX"), ("pandas", "pandas")]
UC_NAME = dict(UC_TOOLS)
# case, title, the data, the question, the one task the case is built around, what that task does
CASES = [
    ("supply-chain", "A software supply chain", "Debian: 59,414 packages",
     "If this package breaks, what else breaks?", "blast-radius-all", "every package answered"),
    ("disease-genes", "Finding genes behind a disease", "STRING: 16,201 human proteins",
     "Which genes should the lab try next?", "sweep", "259 diseases screened"),
    ("fraud-triage", "Triaging suspicious payments", "Elliptic: 203,769 Bitcoin transactions",
     "Which unlabelled payments deserve a look first?", "triage", "40 batches queued"),
    ("city-streets", "The streets of a city", "Berlin: 251,322 junctions",
     "Which streets carry the traffic that is only passing through?", "through-traffic",
     "through traffic estimated"),
    ("shop-baskets", "What a shop's customers buy together", "A UK gift shop: 41,937 orders",
     "Which products belong on a shelf together?", "connectors", "every product ranked"),
    ("site-links", "The internal links of a website", "Simple Wikipedia: 13.3M links",
     "Which pages does your own linking push to the top?", "pagerank", "286,329 pages ranked"),
]
CASE_PAGE = {"fraud-triage": "fraud", "shop-baskets": "shop"}


def uc_rows(case, kind):
    return [r for r in UC if r["case"] == case and r["kind"] == kind]


def uc_fact(case, key, default=None):
    for r in uc_rows(case, "fact"):
        if r["key"] == key:
            return r["value"]
    return default


def uc_number(case, key, how="n"):
    """<!-- uc:number CASE key [n|s|pct|x] --> one measured number, in the sentence."""
    v = uc_fact(case, key)
    if v is None:
        return "?"
    return {"n": lambda x: f"{round(x):,}", "s": seconds, "pct": lambda x: f"{x:.0%}",
            "pct1": lambda x: f"{x:.1%}", "x": times, "f": lambda x: f"{x:.3f}",
            "sci": lambda x: f"{x:.0e}".replace("e-0", " in 10^").replace("e-", " in 10^"),
            "small": lambda x: f"{x:.2g}"}[how](v)


def uc_time(case, task, tool):
    for r in uc_rows(case, "time"):
        if r["task"] == task and r["tool"] == tool:
            return r
    return None


def uc_speedup(case, task, against="networkx", how="x"):
    """How many times faster BloodGraph was than one other tool at one task."""
    mine, other = uc_time(case, task, "bloodgraph"), uc_time(case, task, against)
    if not mine or not other or not mine["seconds"] or not other["seconds"]:
        return "?"
    return times(other["seconds"] / mine["seconds"])


def uc_times(case, *tasks):
    """<!-- uc:times CASE task [task ...] --> a bar panel per task."""
    titles = {r["task"]: r["task"] for r in uc_rows(case, "time")}
    out = []
    for task in (tasks or list(dict.fromkeys(r["task"] for r in uc_rows(case, "time")))):
        rows = [r for r in uc_rows(case, "time") if r["task"] == task]
        if not rows:
            continue
        items, notes = [], {}
        for tool, _ in UC_TOOLS:
            r = next((x for x in rows if x["tool"] == tool), None)
            if r is None:
                continue
            notes[tool] = r.get("note", "")
            items.append((tool, r["seconds"], "cannot do it" if r["status"] == "n/a" else
                          "over the limit" if r["status"] == "timeout" else "not run"))
        if not any(v for _, v, _ in items):
            continue
        out.append(uc_bars(TASKS.get(task, titles[task]), items, notes))
    return '<div class="bench bench-2 uc-times">' + "".join(out) + "</div>"


def uc_bars(title, items, notes):
    top = max(v for _, v, _ in items if v is not None)
    ours = next((v for k, v, _ in items if k == "bloodgraph"), None)
    out = [f'<div class="bench-panel"><h3>{title}</h3>']
    for tool, v, missing in items:
        us = " is-us" if tool == "bloodgraph" else ""
        note = notes.get(tool, "")
        if v is None:
            out.append(f'<div class="bench-row" title="{h.escape(note)}"><span class="who">{UC_NAME[tool]}</span>'
                       f'<span class="track"></span><span class="val">{missing}</span></div>')
            continue
        tip = f"{UC_NAME[tool]}: {seconds(v)}" + (f", {times(v / ours)} BloodGraph's time" if not us and ours else "")
        tip += f" — {note}" if note else ""
        out.append(f'<div class="bench-row{us}" title="{h.escape(tip)}"><span class="who">{UC_NAME[tool]}</span>'
                   f'<span class="track"><span class="fill" style="width:{100 * v / top:.2f}%"></span></span>'
                   f'<span class="val">{seconds(v)}</span></div>')
    return "".join(out) + "</div>"


TASKS = {
    "load": "Read the file",
    "blast-radius-all": "What breaks, for every package",
    "articulation": "Packages that hold it together",
    "kcore": "How deep each package sits",
    "sweep": "259 diseases, start to finish",
    "triage": "Rank the payments in 40 batches",
    "features": "Five measures of every transaction",
    "distances-from-one": "Driving times from 20 depots",
    "through-traffic": "Streets that carry through traffic",
    "cut-junctions": "Junctions that would cut the map",
    "families": "Split the catalogue into families",
    "families-weighted": "The same, using the weights",
    "recommend-all": "What goes with it, for 200 products",
    "connectors": "Products that connect the rest",
    "pagerank": "Rank every page",
    "orphans": "Pages nothing links to",
    "hops-from-home": "Clicks from the front page",
    "what-a-link-would-do": "What a new link would do",
    "profile": "Five measures in one pass",
}


def uc_answer(case, task):
    """<!-- uc:answer CASE task --> the real output of the commands on the page."""
    r = next((x for x in uc_rows(case, "answer") if x["task"] == task), None)
    if r is None:
        return ""
    head = "".join(f"<th>{h.escape(str(c))}</th>" for c in r["columns"])
    body = "".join("<tr>" + "".join(f"<td>{h.escape(str(c))}</td>" for c in row) + "</tr>" for row in r["rows"])
    note = f'<p class="note">{h.escape(r["note"])}</p>' if r.get("note") else ""
    return f'<div class="uc-answer"><table><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table>{note}</div>'


def uc_checks(case):
    """<!-- uc:checks CASE --> what was compared with the established tools, and whether it matched."""
    rows = uc_rows(case, "check")
    if not rows:
        return ""
    out = []
    for r in rows:
        mark = "uc-yes" if r["agrees"] else "uc-no"
        word = "matches" if r["agrees"] else "differs"
        detail = f' <small>{h.escape(r["detail"])}</small>' if r.get("detail") else ""
        out.append(f'<li class="{mark}"><span class="uc-mark">{word}</span>{h.escape(r["what"])}{detail}</li>')
    return f'<ul class="uc-checks">{"".join(out)}</ul>'


def uc_cards(where="usecases"):
    """<!-- uc:cards [home] --> the overview: one card per case."""
    at = "" if where == "usecases" else "usecases/"
    out = []
    for case, title, data, question, task, what in CASES:
        out.append(f'<a href="{at}{CASE_PAGE.get(case, case)}/"><strong>{title}</strong>'
                   f'<small>{question}</small><span class="uc-data">{data}</span>'
                   f'{uc_headline(case, task, what)}</a>')
    return f'<div class="uc-cards">{"".join(out)}</div>'


def uc_headline(case, task, what):
    """The card's number: the case's own task, and how the usual tools did on it."""
    mine = uc_time(case, task, "bloodgraph")
    if not mine or not mine["seconds"]:
        return ""
    others = [(r["seconds"], t) for r, t in ((uc_time(case, task, t), t) for t in ("igraph", "networkx"))
              if r and r["seconds"]]
    line = f'<span class="uc-win">{seconds(mine["seconds"])}, {what}</span>'
    if not others:
        return line + '<span class="uc-vs">igraph and NetworkX cannot do this one</span>'
    best, who = min(others)
    x = best / mine["seconds"]
    verdict = (f"{times(x)} faster than {UC_NAME[who]}" if x > 1.05 else
               f"level with {UC_NAME[who]}" if x > 0.95 else
               f"{UC_NAME[who]} does it in {seconds(best)}")
    return line + f'<span class="uc-vs">{verdict}</span>'


def uc_best_line(case):
    """The biggest measured gap of a case against the usual tools."""
    best, what = None, ""
    for r in uc_rows(case, "time"):
        if r["tool"] != "bloodgraph" or not r["seconds"] or r["task"] == "load":
            continue
        for other in ("networkx", "igraph"):
            o = uc_time(case, r["task"], other)
            if o and o["seconds"]:
                x = o["seconds"] / r["seconds"]
                if best is None or x > best:
                    best, what = x, f"{times(x)} faster than {UC_NAME[other]}: {TASKS.get(r['task'], r['task']).lower()}"
    return what


def uc_summary():
    """<!-- uc:summary --> the four numbers at the top of the overview."""
    tools = {"networkx": [], "igraph": []}
    for case, *_ in CASES:
        for r in uc_rows(case, "time"):
            if r["tool"] != "bloodgraph" or not r["seconds"]:
                continue
            for other in tools:
                o = uc_time(case, r["task"], other)
                if o and o["seconds"]:
                    tools[other].append(o["seconds"] / r["seconds"])
    checks = [r for case, *_ in CASES for r in uc_rows(case, "check")]
    if not checks:
        return ""
    cells = [(str(len(CASES)), "fields, real public data"),
             (times(statistics.median(tools["networkx"])), "faster than NetworkX, middle task"),
             (times(statistics.median(tools["igraph"])), "faster than igraph, middle task"),
             (f"{sum(r['agrees'] for r in checks)}/{len(checks)}", "answers matched the usual tools")]
    return '<div class="kpis">' + "".join(
        f'<div class="stat"><span class="n">{n}</span><span class="l">{l}</span></div>' for n, l in cells) + "</div>"


def uc_table():
    """<!-- uc:table --> every measured task of every case, in one table.

    Each case opens with a row of its own across the whole width, so no cell has to be
    stretched over several rows."""
    out = ['<div class="heat-wrap"><table class="heat uc-all">'
           '<thead><tr><th scope="col">Task</th><th scope="col">BloodGraph</th>'
           '<th scope="col">igraph</th><th scope="col">NetworkX</th></tr></thead><tbody>']
    for case, title, data, *_ in CASES:
        tasks = list(dict.fromkeys(r["task"] for r in uc_rows(case, "time")))
        done = [t for t in tasks if (uc_time(case, t, "bloodgraph") or {}).get("seconds")]
        if not done:
            continue
        out.append(f'<tr class="uc-case"><th scope="colgroup" colspan="4">'
                   f'<a href="{CASE_PAGE.get(case, case)}/">{title}</a>'
                   f'<span class="uc-case-data">{data}</span></th></tr>')
        for task in done:
            mine = uc_time(case, task, "bloodgraph")
            cells = []
            for tool in ("bloodgraph", "igraph", "networkx"):
                r = uc_time(case, task, tool)
                if r is None:
                    cells.append('<td class="h-none">not run</td>')
                elif r["seconds"] is None:
                    cells.append(f'<td class="h-none">{"cannot do it" if r["status"] == "n/a" else r["status"]}</td>')
                else:
                    x = r["seconds"] / mine["seconds"]
                    cls = "" if tool == "bloodgraph" else (
                        "h-loss" if x < 0.95 else "h-tie" if x <= 1.05 else f"h{sum(x >= s for s in STEPS)}")
                    label = seconds(r["seconds"]) + ("" if tool == "bloodgraph" else f"<br><small>{times(x)}</small>")
                    cells.append(f'<td class="{cls}">{label}</td>')
            out.append(f'<tr><th scope="row" class="uc-task">{TASKS.get(task, task)}</th>{"".join(cells)}</tr>')
    return "".join(out) + "</tbody></table></div>"


def uc_seconds(case, task, tool="bloodgraph"):
    """<!-- uc:seconds CASE task [tool] --> one measured time, in the sentence."""
    r = uc_time(case, task, tool)
    return seconds(r["seconds"]) if r and r["seconds"] else "?"


UC_MAKE = {"times": uc_times, "seconds": uc_seconds, "answer": uc_answer, "checks": uc_checks, "cards": uc_cards,
           "summary": uc_summary, "table": uc_table, "number": uc_number, "speedup": uc_speedup}
