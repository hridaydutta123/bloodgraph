#!/usr/bin/env python3
"""The two pictures on the use-case pages, drawn from the same data the pages are measured on.

    python3 bench/usecases/figures.py          # writes docs/img/usecases/

Colours are the site's, checked for colour-blind readers with the data-viz validator:
light #b3202e #2f6f9f #c08a1e, dark #e25561 #5b96cf #c3952f.
"""
import os, random, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as c

OUT = c.ROOT / "docs" / "img" / "usecases"
THEMES = {
    "light": dict(ink="#221a1b", mute="#6a5f61", face="#ffffff", quiet="#d8d0d1",
                  series=["#b3202e", "#2f6f9f", "#c08a1e"], ramp=["#e8a6ad", "#cf4f5c", "#8f1019"]),
    "dark": dict(ink="#efe8e9", mute="#b3a7a9", face="#1d1617", quiet="#45393b",
                 series=["#e25561", "#5b96cf", "#c3952f"], ramp=["#6d2b32", "#c0545f", "#ff9aa3"]),
}


def setup(theme):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    t = THEMES[theme]
    plt.rcParams.update({
        "figure.facecolor": t["face"], "axes.facecolor": t["face"], "savefig.facecolor": t["face"],
        "text.color": t["ink"], "axes.labelcolor": t["ink"], "xtick.color": t["mute"], "ytick.color": t["mute"],
        "axes.edgecolor": t["quiet"], "font.family": "sans-serif",
        "font.sans-serif": ["DejaVu Sans"], "svg.fonttype": "none",
    })
    return plt, t


# ---------------------------------------------------------------- Berlin
def berlin(theme):
    """Every road of Berlin, with the ones carrying through traffic picked out."""
    plt, t = setup(theme)
    import matplotlib.collections as mc

    at = {}
    for line in open(c.DATA / "osm" / "berlin_xy.csv"):
        v, lat, lon = line.split(",")
        at[int(v)] = (float(lon), float(lat))
    load = {}
    rows = c.bg("edge-betweenness", c.WORK / "berlin.bgraph", "--samples", 200,
                "--top", 500_000, "--format", "csv").strip().split("\n")[1:]
    for line in rows:
        a, b, s = line.split(",")
        load[(int(a), int(b))] = float(s)
    top = sorted(load.values(), reverse=True)
    cuts = [top[int(len(top) * p)] for p in (0.02, 0.005, 0.001)]

    quiet, bands = [], [[], [], []]
    for (a, b), s in load.items():
        if a not in at or b not in at:
            continue
        seg = (at[a], at[b])
        if s >= cuts[2]:
            bands[2].append(seg)
        elif s >= cuts[1]:
            bands[1].append(seg)
        elif s >= cuts[0]:
            bands[0].append(seg)
        else:
            quiet.append(seg)

    fig, ax = plt.subplots(figsize=(10.4, 6.4))
    ax.add_collection(mc.LineCollection(quiet, colors=t["quiet"], linewidths=.22))
    for band, colour, width in zip(bands, t["ramp"], (.7, 1.3, 2.2)):
        ax.add_collection(mc.LineCollection(band, colors=colour, linewidths=width))
    xs = [p[0] for s in quiet for p in s]
    ys = [p[1] for s in quiet for p in s]
    ax.set_xlim(min(xs), max(xs))
    ax.set_ylim(min(ys), max(ys))
    ax.set_aspect(1 / 0.61)        # degrees of longitude are shorter this far north
    ax.axis("off")
    ax.set_title("Berlin: the streets that carry through traffic", loc="left",
                 fontsize=15, fontweight="bold", pad=12)
    for i, (label, colour) in enumerate(zip(("busiest 2%", "busiest 0.5%", "busiest 0.1%"), t["ramp"])):
        ax.plot([], [], color=colour, lw=1.6 + i, label=label)
    leg = ax.legend(loc="upper left", frameon=False, fontsize=11, labelcolor=t["mute"], handlelength=1.6,
                    bbox_to_anchor=(0, .99))
    for text in leg.get_texts():
        text.set_color(t["mute"])
    fig.tight_layout(rect=(0, .035, 1, 1))
    fig.text(.012, .014, "Every road a car may drive, from OpenStreetMap. Load estimated from 200 "
             "starting junctions with one bloodgraph command.", fontsize=9, color=t["mute"])
    fig.savefig(OUT / ("berlin-traffic" + ("-dark" if theme == "dark" else "") + ".png"), dpi=165,
                bbox_inches="tight", pad_inches=.12)
    plt.close(fig)


# ---------------------------------------------------------------- disease genes
def genes(theme):
    """Where the hidden genes come back, for three ways of ranking."""
    plt, t = setup(theme)
    import bloodgraph as bg
    import networkx as nx
    sys.path.insert(0, str(c.ROOT / "bench" / "usecases"))
    from disease_genes import load_diseases, split, where, LINKS

    g = bg.read(LINKS, weighted=True)
    known = set(g.degree())
    degree = g.degree()
    G = nx.Graph()
    for line in open(LINKS):
        a, b, w = line.split(",")
        G.add_edge(a, b, weight=float(w))
    cases = load_diseases(known)
    places = {"Spreading through the network": [], "Direct partners of the known genes": [],
              "The proteins with the most links": []}
    for i, (cid, _, genes_of) in enumerate(cases):
        seeds, hidden = split(genes_of, i)
        partners = {}
        for v in seeds:
            for w, e in G[v].items():
                partners[w] = partners.get(w, 0) + e["weight"]
        spread = g.pagerank(personalization=list(seeds), weighted=True, threads=8)
        for key, scores in zip(places, (spread, partners, degree)):
            places[key].append(where(scores, seeds, hidden, known))

    cuts = [10, 20, 50, 100, 200, 500, 1000, 2000, 5000]
    fig, ax = plt.subplots(figsize=(7.4, 4.6))
    for (label, lists), colour, dash in zip(places.items(), t["series"], ("-", "--", ":")):
        ys = [100 * sum(sum(p <= k for p in l) / len(l) for l in lists) / len(lists) for k in cuts]
        ax.plot(cuts, ys, dash, color=colour, lw=2.2 if dash == "-" else 1.8, solid_capstyle="round")
        ax.annotate(label, (cuts[-1], ys[-1]), xytext=(6, 0), textcoords="offset points",
                    color=colour, fontsize=9, va="center", fontweight="bold" if dash == "-" else "normal")
    ax.set_xscale("log")
    ax.set_xticks(cuts)
    ax.set_xticklabels([f"{k:,}" for k in cuts], fontsize=9)
    ax.set_xlabel("How many genes the lab would look at", fontsize=10)
    ax.set_ylabel("Hidden genes found (%)", fontsize=10)
    ax.set_title("Half of each disease's known genes hidden, then looked for again",
                 loc="left", fontsize=12, fontweight="bold", pad=12)
    ax.grid(axis="y", color=t["quiet"], lw=.6)
    ax.set_axisbelow(True)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    ax.set_xlim(cuts[0], cuts[-1] * 3.4)
    ax.set_ylim(0, 100)
    fig.text(.01, .015, f"Mean over {len(cases)} diseases, 16,201 proteins. Lines end at 5,000 of them.",
             fontsize=8, color=t["mute"])
    fig.tight_layout(rect=(0, .03, 1, 1))
    fig.savefig(OUT / ("gene-recall" + ("-dark" if theme == "dark" else "") + ".svg"))
    plt.close(fig)


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    want = sys.argv[1:] or ["berlin", "genes"]
    for theme in ("light", "dark"):
        if "berlin" in want:
            berlin(theme)
        if "genes" in want:
            genes(theme)
    print("wrote", sorted(p.name for p in OUT.iterdir()))
