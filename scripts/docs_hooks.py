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


def figure_card(name, title, text, code):
    """One example: the figure, what it is for, its files, and the code that made it."""
    at = f"img/gallery/{name}"
    return (f'<div class="fig-card" markdown>\n\n### {title} {{ #{name} }}\n\n{text}\n\n'
            f'![{title}]({at}.svg#only-light){{ loading=lazy }}\n![{title}]({at}-dark.svg#only-dark){{ loading=lazy }}\n\n'
            f'??? note "Code"\n\n    ```python\n    import bloodgraph as bg\n\n' + "".join(f"    {l}\n" for l in code.replace("{}", name + ".pdf").split("\n"))
            + f'    ```\n\n<p class="fig-files"><a href="../{at}.pdf" download>PDF</a><a href="../{at}.svg" download>SVG</a></p>\n\n</div>\n')


def on_page_markdown(md, page, config, files):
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
