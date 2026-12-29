"""MkDocs hooks for the documentation site.

- The page band (overrides/main.html) shows the title, so the first <h1> is
  removed from the page body.
- `<!-- bench-chart -->` becomes a chart drawn from bench/results/, so the
  picture cannot drift from the published measurements.
"""
import html as h
import json
import os
import re

RESULTS = os.path.join(os.path.dirname(__file__), "..", "bench", "results", "scale_kernel.jsonl")
MARK = "<!-- bench-chart -->"
ENGINES = [("bloodgraph", "bloodgraph"), ("networkit", "NetworKit"), ("graph-tool", "graph-tool"),
           ("igraph", "igraph"), ("cugraph", "cuGraph (GPU)")]
PANELS = [("pagerank", "PageRank"), ("components", "Components"), ("kcore", "k-core"),
          ("triangles", "Triangles"), ("louvain", "Louvain"), ("betweenness", "Betweenness, 16 sources")]


def seconds(x):
    return f"{x:.3f} s" if x < 0.1 else f"{x:.2f} s" if x < 10 else f"{x:.1f} s" if x < 100 else f"{x:,.0f} s"


def chart(graph="livejournal"):
    with open(RESULTS) as f:
        rows = [r for r in map(json.loads, f) if r["graph"] == graph and r["status"] == "ok"]
    out = ['<div class="bench">']
    for algo, title in PANELS:
        best = {}
        for r in rows:
            if r["algo"] == algo:
                best[r["lib"]] = min(r["compute_s"], best.get(r["lib"], float("inf")))
        top = max(best[k] for k, _ in ENGINES if k in best)
        out.append(f'<div class="bench-panel"><h3>{title}</h3>')
        for key, name in ENGINES:
            if key not in best:
                out.append(f'<div class="bench-row is-missing"><span class="who">{name}</span>'
                           '<span class="track"></span><span class="val">n/a</span></div>')
                continue
            v = best[key]
            mine = key == "bloodgraph"
            tip = f"{name}: {seconds(v)}" + ("" if mine else f", {v / best['bloodgraph']:.1f}x bloodgraph's time")
            out.append(f'<div class="bench-row{" is-us" if mine else ""}" title="{h.escape(tip)}">'
                       f'<span class="who">{name}</span><span class="track">'
                       f'<span class="fill" style="width:{100 * v / top:.2f}%"></span></span>'
                       f'<span class="val">{seconds(v)}</span></div>')
        out.append("</div>")
    out.append("</div>")
    return "".join(out)


def on_page_content(html, page, config, files):
    if MARK in html:
        html = html.replace(MARK, chart())
    if not page.meta.get("template"):
        html = re.sub(r"<h1[^>]*>.*?</h1>", "", html, count=1, flags=re.S)
    return html
