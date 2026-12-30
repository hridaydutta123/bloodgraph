#!/usr/bin/env python3
"""Draw the README pictures (docs/img/readme-*.svg) from bench/results/.

Run it after the results change:  python3 scripts/readme_charts.py
"""
import html
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import docs_hooks as d  # noqa: E402

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "docs", "img")
FONT = "-apple-system,BlinkMacSystemFont,'Segoe UI',Helvetica,Arial,sans-serif"
THEMES = {
    "light": dict(ink="#221a1b", mute="#6a5f61", line="#e6dcdd", card="#ffffff", bar="#b9b0b1", us="#b3202e",
                  steps=["#f9e6e8", "#f0c3c8", "#e29aa2", "#b3202e", "#7a0f17"], lo="#2b1719", hi="#ffffff", loss="#d9dee2"),
    "dark": dict(ink="#efe8e9", mute="#b3a7a9", line="#3a2f31", card="#1d1617", bar="#6b5f61", us="#e25561",
                 steps=["#331b1e", "#54222a", "#802a36", "#ee8c95", "#ffd0d4"], lo="#fbeef0", hi="#2b1012", loss="#3d464d"),
}
W = 960


def text(x, y, s, fill, size=14, weight=400, anchor="start", extra=""):
    return (f'<text x="{x:g}" y="{y:g}" fill="{fill}" font-size="{size}" font-weight="{weight}" '
            f'text-anchor="{anchor}"{extra}>{html.escape(s)}</text>')


def save(name, h, body, label):
    with open(os.path.join(OUT, name), "w") as f:
        f.write(f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{h}" viewBox="0 0 {W} {h}" '
                f'font-family="{FONT}" role="img" aria-label="{html.escape(label)}">{body}</svg>\n')


def panel(c, x, y, w, title, items, fmt):
    """A card of horizontal bars, linear from zero. Returns svg and height."""
    row, h = 25, 50 + 25 * len(items) + 8
    left, right = x + 122, x + w - 78
    top = max(v for _, v in items if v is not None)
    s = [f'<rect x="{x + .5}" y="{y + .5}" width="{w - 1}" height="{h - 1}" rx="12" fill="{c["card"]}" stroke="{c["line"]}"/>',
         text(x + 18, y + 31, title, c["ink"], 16, 700)]
    for i, (lib, v) in enumerate(items):
        us, ty = lib == "bloodgraph", y + 61 + row * i
        ink, weight = (c["ink"], 700) if us else (c["mute"], 400)
        s.append(text(x + 18, ty, d.NAME[lib], ink, 13.5, weight))
        s.append(text(x + w - 18, ty, "n/a" if v is None else fmt(v), ink, 13.5, weight, "end"))
        if v is not None:
            b = max(3.0, (right - left) * v / top)
            r = min(4.0, b / 2)
            s.append(f'<path fill="{c["us"] if us else c["bar"]}" d="M{left} {ty - 11}h{b - r:.1f}a{r} {r} 0 0 1 {r} {r}'
                     f'v{12 - 2 * r}a{r} {r} 0 0 1 -{r} {r}h-{b - r:.1f}z"/>')
    return "".join(s), h


def speed(theme, c):
    g, body, gap = "livejournal", [], 15
    w = (W - 2 * gap) / 3
    for i, (a, title) in enumerate(d.ALGOS):
        items = [(l, (d.best(g, a, l) or {}).get("compute_s")) for l in d.HOME]
        s, h = panel(c, (i % 3) * (w + gap), (i // 3) * (183 + gap), w, title, items, d.seconds)
        body.append(s)
    save(f"readme-speed-{theme}.svg", 2 * h + gap, "".join(body),
         "Compute time on LiveJournal for six algorithms and five engines. bloodgraph is fastest in all six.")


def job(theme, c):
    got = {r["lib"]: r for r in d.JOBS if (r["graph"], r["algo"], r["status"]) == ("livejournal", "pagerank", "ok")}
    w = (W - 15) / 2
    a, h = panel(c, 0, 0, w, "Total time", [(l, got[l]["wall_s"]) for l in d.HOME], d.seconds)
    b, _ = panel(c, w + 15, 0, w, "Peak system memory", [(l, got[l]["rss_mib"]) for l in d.HOME],
                 lambda v: f"{v / 1024:.1f} GiB")
    save(f"readme-job-{theme}.svg", h, a + b, "PageRank on LiveJournal from a text file: total time and peak memory by engine.")


def grid(theme, c):
    graphs = d.PRESENT
    cw, ch, left, body, y = 128, 38, 188, [], 0
    for title, rivals in (("Times faster than the best CPU library", d.CPU),
                          ("Times faster than cuGraph on an RTX 4060", ["cugraph"])):
        body.append(text(0, y + 20, title, c["ink"], 17, 700))
        for i, (_, name) in enumerate(d.ALGOS):
            body.append(text(left + cw * (i + .5), y + 48, name, c["mute"], 13.5, 600, "middle"))
        y += 58
        for g in graphs:
            body.append(text(0, y + 24, d.DATASETS[g][0], c["ink"], 14, 600))
            for i, (a, _) in enumerate(d.ALGOS):
                x, other = left + cw * i, [b for b in (d.best(g, a, l) for l in rivals) if b]
                fill, ink, label, size, weight, stroke = "none", c["mute"], "out of memory", 12, 400, c["line"]
                if other:
                    v = min(o["compute_s"] for o in other) / d.best(g, a, "bloodgraph")["compute_s"]
                    label, size, weight = d.times(v), 15, 700
                    if 0.95 <= round(v, 2) <= 1.05:
                        label += " (tie)"
                    elif v < 1:
                        label += " (slower)"
                        fill, stroke, ink = c["loss"], "none", c["ink"]
                    elif v > 1:
                        k = sum(v >= s for s in d.STEPS)
                        fill, stroke, ink = c["steps"][k], "none", c["hi"] if k > 2 else c["lo"]
                body.append(f'<rect x="{x + 1.5}" y="{y + 1.5}" width="{cw - 3}" height="{ch - 3}" rx="6" '
                            f'fill="{fill}" stroke="{stroke}"/>' + text(x + cw / 2, y + 24.5, label, ink, size, weight, "middle"))
            y += ch
        y += 26
    save(f"readme-grid-{theme}.svg", y - 20, "".join(body), "How many times faster bloodgraph is, by dataset and algorithm.")


def hero():
    def net(dx, dy):
        pts = [(60, 220, 5), (170, 90, 7), (300, 160, 11), (420, 60, 8), (560, 130, 6), (480, 240, 5)]
        return (f'<g transform="translate({dx} {dy}) scale(.55)"><path d="M60 220 170 90 300 160 420 60 560 130 480 240 '
                '300 160M170 90 420 60M60 220 300 160M420 60 480 240" fill="none" stroke="#fff" stroke-opacity=".16"/>'
                + "".join(f'<circle cx="{x}" cy="{y}" r="{r}" fill="#fff" fill-opacity=".24"/>' for x, y, r in pts) + "</g>")
    graphs = d.PRESENT

    def won(rivals):
        w = n = 0
        for g in graphs:
            for a, _ in d.ALGOS:
                other = [b["compute_s"] for b in (d.best(g, a, l) for l in rivals) if b]
                if other:
                    n, w = n + 1, w + (d.best(g, a, "bloodgraph")["compute_s"] < min(other))
        return f"{w}/{n}"
    stats = [(won(d.CPU), "CPU speed tests won"), (won(["cugraph"]), "won against cuGraph, RTX 4060"),
             ("117M", "edges on a desktop PC"), ("0", "packages to install")]
    s = ['<defs><linearGradient id="g" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#c93542"/>'
         '<stop offset=".45" stop-color="#b3202e"/><stop offset="1" stop-color="#7f1018"/></linearGradient></defs>'
         f'<rect width="{W}" height="330" rx="16" fill="url(#g)"/>', net(-110, 150), net(715, 5),
         text(W / 2, 98, "BloodGraph", "#fff", 68, 800, "middle", ' letter-spacing="-2.5"'),
         text(W / 2, 142, "Understand huge networks in seconds.", "#fff", 23, 600, "middle"),
         text(W / 2, 172, "GPU-class speed, on a CPU. One download.", "#ffe3e6", 17, 400, "middle"),
         '<rect x="90" y="212" width="780" height="88" rx="12" fill="#1b0a0c" fill-opacity=".82"/>']
    for i, (n, label) in enumerate(stats):
        x = 90 + 195 * (i + .5)
        s += [text(x, 252, n, "#fff", 29, 800, "middle"), text(x, 278, label, "#f0cfd3", 14, 400, "middle")]
    save("readme-hero.svg", 330, "".join(s), "BloodGraph: understand huge networks in seconds.")


if __name__ == "__main__":
    hero()
    for t, colors in THEMES.items():
        speed(t, colors)
        job(t, colors)
        grid(t, colors)
