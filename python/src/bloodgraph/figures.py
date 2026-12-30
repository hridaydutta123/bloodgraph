"""Publication figures of networks: g.plot("network", "figure.pdf").

Every figure is an SVG or PDF drawing made without any other package.
"""
import math
from array import array

from ._canvas import Figure, text_width

__all__ = ["KINDS", "THEMES", "Figure", "degree_distributions", "panel", "plot"]

THEMES = {
    "light": dict(surface="#ffffff", ink="#191919", muted="#666666", grid="#e7e7e7", axis="#c2c2c2", link="#8f8f8f", other="#b4b4b4",
                  series=("#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#ec4647"),
                  ramp=("#cce3fd", "#9dc8f7", "#6aabf1", "#338ced", "#2370cd", "#1757ac", "#0e3d7e"),
                  low="#dc3c3d", middle="#efefef", high="#257de0"),
    "dark": dict(surface="#191919", ink="#efefef", muted="#9c9c9c", grid="#303030", axis="#474747", link="#7a7a7a", other="#5c5c5c",
                 series=("#338ced", "#e76624", "#00a888", "#d28e05", "#e24d8b", "#0aac23", "#9887ef", "#eb6263"),
                 ramp=("#0e3d7e", "#1757ac", "#2370cd", "#338ced", "#6aabf1", "#9dc8f7", "#cce3fd"),
                 low="#eb6263", middle="#383838", high="#338ced"),
}
WIDTHS = {"column": 3.5, "medium": 5.0, "page": 7.2}  # inches
MEASURES = {"degree": "Degree", "pagerank": "PageRank", "betweenness": "Betweenness", "closeness": "Closeness", "harmonic": "Harmonic",
            "eigenvector": "Eigenvector", "katz": "Katz", "core_numbers": "Core number", "clustering": "Clustering",
            "vertex_triangles": "Triangles"}
MOST = 5000  # vertices in a drawing that shows every one of them


# ---- helpers

class _Data:
    """What the figures need from a graph, asked for once."""

    def __init__(self, g):
        self.g, self.names, self._scores, self._loose = g, list(g._all_names()), {}, None
        self.at = {v: i for i, v in enumerate(self.names)}

    def score(self, by):
        """(list in vertex order, title) for a measure's name or a {vertex: value} dict."""
        if isinstance(by, dict):
            return [float(by.get(v, 0)) for v in self.names], "Value"
        if by not in MEASURES:
            raise ValueError(f"unknown measure {by!r}: use a dict or one of {', '.join(MEASURES)}")
        if by not in self._scores:
            if by in ("clustering", "vertex_triangles") and self.g.directed:
                found = getattr(self.undirected(), by)()
                self._scores[by] = [found[i] for i in range(len(self.names))]
            else:
                found = getattr(self.g, by)()
                self._scores[by] = [found[v] for v in self.names]
        return self._scores[by], MEASURES[by]

    def small(self, kind):
        if len(self.names) > MOST:
            raise ValueError(f"{kind!r} draws every vertex and stops at {MOST:,}; this graph has {len(self.names):,}. "
                             'Use "ego" for one neighborhood, or "degrees", "communities" or "mixing" for the whole graph')
        if not self.names:
            raise ValueError("the graph has no vertices")

    def neighbors(self):
        """Lists of neighbor numbers, read from the graph file."""
        n = len(self.names)
        with open(self.g.path, "rb") as f:
            f.seek(32)
            offsets, targets = array("Q"), array("I")
            offsets.frombytes(f.read(8 * (n + 1)))
            targets.frombytes(f.read(4 * offsets[-1] if n else 0))
        return [targets[offsets[v]:offsets[v + 1]].tolist() for v in range(n)]

    def links(self):
        """Each link once, as pairs of numbers."""
        directed = self.g.directed
        return [(u, v) for u, x in enumerate(self.neighbors()) for v in x if u < v or directed and u != v]

    def undirected(self):
        """The graph itself, or a copy that ignores directions, with vertices 0..n-1."""
        if not self.g.directed:
            return self.g
        if self._loose is None:
            from . import Graph
            self._loose = Graph(self.links(), nodes=range(len(self.names)))
        return self._loose

    def groups(self):
        """(community of each vertex, community sizes), numbered from the largest."""
        sets = self.undirected().communities()
        if self.g.directed:
            sets = [{self.names[i] for i in s} for s in sets]
        sets.sort(key=lambda s: (-len(s), min(self.at[v] for v in s)))
        member = [0] * len(self.names)
        for c, s in enumerate(sets):
            for v in s:
                member[self.at[v]] = c
        return member, [len(s) for s in sets]


def _mix(a, b, t):
    return "#" + "".join(f"{round(int(a[i:i + 2], 16) * (1 - t) + int(b[i:i + 2], 16) * t):02x}" for i in (1, 3, 5))


def _ramp(colors, t):
    """Color at t in 0..1 along the list."""
    x = max(0.0, min(1.0, t)) * (len(colors) - 1)
    i = min(int(x), len(colors) - 2)
    return _mix(colors[i], colors[i + 1], x - i)


def _number(x):
    if x == int(x) and abs(x) < 1e15:
        x = int(x)
        for size, unit in ((10**9, "B"), (10**6, "M"), (10**4, "K")):
            if abs(x) >= size:
                return f"{x / (1000 if unit == 'K' else size):.3g}{unit}"
        return f"{x:,}"
    return f"{x:,.0f}" if abs(x) >= 1000 else f"{x:.3g}" if abs(x) >= 1e-3 else f"{x:.1e}"


def _steps(lo, hi, count=5):
    """Round tick values that cover lo..hi."""
    span = (hi - lo) or 1
    raw = span / count
    unit = 10 ** math.floor(math.log10(raw))
    step = next(m * unit for m in (1, 2, 2.5, 5, 10) if m * unit >= raw * 0.999)
    first, out = math.floor(lo / step + 1e-9), []
    while True:
        out.append(round((first + len(out)) * step, 12))
        if out[-1] >= hi - 1e-9 * span:
            return out


def _ranks(x):
    order, out, i = sorted(range(len(x)), key=x.__getitem__), [0.0] * len(x), 0
    while i < len(x):
        j = i
        while j + 1 < len(x) and x[order[j + 1]] == x[order[i]]:
            j += 1
        for k in range(i, j + 1):
            out[order[k]] = (i + j) / 2
        i = j + 1
    return out


def spearman(x, y):
    """Rank correlation, or None if one side is constant."""
    a, b = _ranks(x), _ranks(y)
    m = (len(x) - 1) / 2
    top = sum((p - m) * (q - m) for p, q in zip(a, b))
    size = math.sqrt(sum((p - m) ** 2 for p in a) * sum((q - m) ** 2 for q in b))
    return top / size if size else None


def _short(s, most, size=8):
    s = str(s)
    if text_width(s, size) <= most:
        return s
    while s and text_width(s + "...", size) > most:
        s = s[:-1]
    return s.rstrip() + "..."


def _titled(f, t, title, sub=None):
    """Draw the title; return the y where the figure may start."""
    y = 6
    if title:
        f.text(10, y + 11, title, size=10, bold=True, color=t["ink"])
        y += 17
    if sub:
        f.text(10, y + 9, sub, size=8, color=t["muted"])
        y += 13
    return y + 4


def _key(f, t, x, y, entries, most):
    """A row of color dots with names, wrapped at `most`; returns the y below it."""
    at = x
    for color, name in entries:
        w = (9 if color else 0) + text_width(name, 7.5) + (12 if color else 8)
        if at > x and at + w - 12 > most:
            at, y = x, y + 12
        if color:
            f.circle(at + 3, y - 2.6, 3, fill=color)
        f.text(at + (9 if color else 0), y, name, size=7.5, color=t["muted"])
        at += w
    return y + 8


class _Axes:
    """A plot area with ticks and grid."""

    def __init__(self, f, t, box, x, y, xname="", yname="", log=(False, False), xgrid=False, xticks=True, percent=False):
        (self.x0, self.y0, self.x1, self.y1), self.log = box, log
        self.x, self.y = (self._limits(v, l) for v, l in zip((x, y), log))
        ticks = self._ticks(self.y, log[1], percent)
        wide = max(text_width(name, 7.5) for _, name in ticks)
        self.x0 = max(self.x0, wide + 23)
        for v, name in ticks:
            p = self.at(None, v)[1]
            f.line((self.x0, p), (self.x1, p), stroke=t["grid"], width=0.6)
            f.text(self.x0 - 5, p + 2.6, name, size=7.5, color=t["muted"], anchor="end")
        for v, name in self._ticks(self.x, log[0]) if xticks else ():
            p = self.at(v, None)[0]
            if xgrid:
                f.line((p, self.y0), (p, self.y1), stroke=t["grid"], width=0.6)
            f.text(p, self.y1 + 11, name, size=7.5, color=t["muted"], anchor="middle")
        f.line((self.x0, self.y1), (self.x1, self.y1), stroke=t["axis"], width=0.8)
        f.text((self.x0 + self.x1) / 2, self.y1 + 24, xname, color=t["muted"], anchor="middle")
        f.text(self.x0 - wide - 12, (self.y0 + self.y1) / 2, yname, color=t["muted"], anchor="middle", angle=-90)

    @staticmethod
    def _limits(v, log):
        lo, hi = v
        if log:
            lo, hi = math.floor(math.log10(lo) + 1e-9), math.ceil(math.log10(hi) - 1e-9)
            return (lo, hi if hi > lo else lo + 1)
        ticks = _steps(lo, hi if hi > lo else lo + 1)
        return ticks[0], ticks[-1]

    @staticmethod
    def _ticks(lim, log, percent=False):
        if not log:
            return [(v, _number(v)) for v in _steps(*lim)]
        step = max(1, math.ceil((lim[1] - lim[0]) / 6))
        return [(10.0 ** e, f"{10.0 ** (e + 2):.{max(0, -e - 2)}f}%" if percent else _number(10 ** e) if e >= 0 else f"{10.0 ** e:.{-e}f}") for e in range(lim[1], lim[0] - 1, -step)]

    def at(self, x, y):
        def share(v, lim, log):
            return 0 if v is None else ((math.log10(v) if log else v) - lim[0]) / (lim[1] - lim[0])
        return (self.x0 + share(x, self.x, self.log[0]) * (self.x1 - self.x0), self.y1 - share(y, self.y, self.log[1]) * (self.y1 - self.y0))


def _labels(f, t, points, box, size=7.5):
    """Name points (x, y, radius, name), most important first, without overlaps."""
    taken = [(x - r, y - r, x + r, y + r) for x, y, r, _ in points]
    for i, (x, y, r, name) in enumerate(points):
        name = _short(name, 90, size)
        w = text_width(name, size)
        for left, base in ((x + r + 2, y + 2.6), (x - r - 2 - w, y + 2.6), (x - w / 2, y - r - 2.5), (x - w / 2, y + r + 7.5)):
            b = (left - 1, base - 6, left + w + 1, base + 2)
            if b[0] < box[0] or b[2] > box[2] or b[1] < box[1] or b[3] > box[3]:
                continue
            if any(b[0] < q[2] and q[0] < b[2] and b[1] < q[3] and q[1] < b[3] for j, q in enumerate(taken) if j != i):
                continue
            taken.append(b)
            f.text(left, base, name, size=size, color=t["ink"], halo=t["surface"])
            break


def _community_colors(t, sizes):
    """At most seven colors; smaller communities share a gray."""
    named = min(len(sizes), 8 if len(sizes) <= 8 else 7)
    colors = [t["series"][c] if c < named else t["other"] for c in range(len(sizes))]
    key = [(None, "Community"), *((colors[c], str(c + 1)) for c in range(named))]
    if len(sizes) > named:
        key.append((t["other"], f"{len(sizes) - named} smaller"))
    return colors, key


def _positions(d, box, places=None):
    """Vertex positions that fill the box."""
    if places is None:
        x, y = d.g._columns("layout")[1:]
    else:
        x, y = zip(*(places[v] for v in d.names))
    x0, y0, x1, y1 = box
    if places is None:  # turn the long side of the drawing along the long side of the box
        n = len(x)
        mx, my = sum(x) / n, sum(y) / n
        xx, yy, xy = (sum((p - mx) * (q - my) if i == 2 else (p - mx) ** 2 if i == 0 else (q - my) ** 2 for p, q in zip(x, y)) for i in range(3))
        turn = -0.5 * math.atan2(2 * xy, xx - yy) + (math.pi / 2 if y1 - y0 > x1 - x0 else 0)
        c, s = math.cos(turn), math.sin(turn)
        x, y = [(p - mx) * c - (q - my) * s for p, q in zip(x, y)], [(p - mx) * s + (q - my) * c for p, q in zip(x, y)]
    (a, b), (c, e) = (min(x), max(x)), (min(y), max(y))
    k = min((x1 - x0) / ((b - a) or 1), (y1 - y0) / ((e - c) or 1))
    return [((x0 + x1) / 2 + (p - (a + b) / 2) * k, (y0 + y1) / 2 + (q - (c + e) / 2) * k) for p, q in zip(x, y)]


def _apart(at, r, box, gap=1.0):
    """Push overlapping dots apart."""
    at, cell = [list(p) for p in at], 2 * max(r) + gap
    for _ in range(60):
        grid, moved = {}, False
        for v, (x, y) in enumerate(at):
            grid.setdefault((int(x // cell), int(y // cell)), []).append(v)
        for (i, j), here in grid.items():
            near = [u for a in (i - 1, i, i + 1) for b in (j - 1, j, j + 1) for u in grid.get((a, b), ())]
            for v in here:
                for u in near:
                    if u <= v:
                        continue
                    dx, dy = at[u][0] - at[v][0], at[u][1] - at[v][1]
                    d, want = math.hypot(dx, dy), r[u] + r[v] + gap
                    if d < want - 0.05:
                        if d < 1e-6:
                            dx, dy, d = math.cos(v), math.sin(v), 1.0
                        push, moved = (want - d) / 2 if d != 1.0 else want / 2, True
                        for w, sign in ((u, 1), (v, -1)):
                            at[w][0] = min(box[2], max(box[0], at[w][0] + sign * push * dx / d))
                            at[w][1] = min(box[3], max(box[1], at[w][1] + sign * push * dy / d))
        if not moved:
            break
    return [tuple(p) for p in at]


def _radii(values, small, large):
    top = max(values) if values else 0
    return [small + (large - small) * math.sqrt(max(v, 0) / top) if top else (small + large) / 2 for v in values]


def _arrow(f, a, b, r, color, opacity, width):
    """A line from a to the edge of the dot at b, with a head."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    size = math.hypot(dx, dy)
    if size <= r + 4:
        return
    dx, dy = dx / size, dy / size
    x, y = b[0] - dx * (r + 1.2), b[1] - dy * (r + 1.2)
    f.line(a, (x - dx * 3, y - dy * 3), stroke=color, width=width, opacity=opacity)
    f.path([("M", x, y), ("L", x - dx * 4 - dy * 1.7, y - dy * 4 + dx * 1.7), ("L", x - dx * 4 + dy * 1.7, y - dy * 4 - dx * 1.7), ("Z",)],
           fill=color, opacity=opacity)


# ---- drawings of the network

def network(d, t, w, h, title, color="community", size="degree", labels=10, positions=None):
    """The whole network. color: "community", a measure or {vertex: value}."""
    d.small("network")
    h = h or w * 0.8
    f = Figure(w, h, t["surface"])
    top = _titled(f, t, title)
    weight, _ = d.score(size)
    n = len(d.names)
    # dots cover about a tenth of the page, whatever its size
    large = max(1.2, min(9, math.sqrt(w * h / n) * (0.46 if n <= 150 else 0.27)))
    r = _radii(weight, large / 3.2, large)
    box = (large + 6, top + large, w - large - 6, h - 26 - large)
    at = _positions(d, box, positions)
    if positions is None:
        at = _apart(at, r, box, 1.0 if n <= 500 else 0.3)
    member = None
    if color == "community":
        member, sizes = d.groups()
        palette, key = _community_colors(t, sizes)
        fill = [palette[c] for c in member]
        _key(f, t, 10, h - 9, key, w - 10)
    else:
        value, name = d.score(color)
        lo, hi = min(value), max(value)
        ramp = t["ramp"]
        fill = [_ramp(ramp, (v - lo) / ((hi - lo) or 1)) for v in value]
        _scale(f, t, 10, h - 14, name, lo, hi, ramp)
    links = d.links()
    faint = 0.55 if len(links) < 300 else 0.35 if len(links) < 2000 else 0.18
    wide = 0.8 if len(links) < 2000 else 0.5
    for u, v in links:
        same = member is not None and member[u] == member[v]
        c = fill[u] if same else t["link"]
        if d.g.directed and n <= 200:
            _arrow(f, at[u], at[v], r[v], c, faint, wide)
        else:
            f.line(at[u], at[v], stroke=c, width=wide, opacity=faint)
    order = sorted(range(n), key=lambda v: -weight[v])
    for v in reversed(order):
        f.circle(*at[v], r[v], fill=fill[v], stroke=t["surface"], width=1 if n <= 500 else 0.4,
                 tip=f"{d.names[v]}: {_number(weight[v])}")
    _labels(f, t, [(*at[v], r[v], d.names[v]) for v in order[:n if labels is True else int(labels)]], (2, top - 6, w - 2, h - 20))
    return f


def _scale(f, t, x, y, name, lo, hi, ramp):
    """A color scale with its two ends."""
    f.text(x, y + 6, name, size=7.5, color=t["muted"])
    x += text_width(name, 7.5) + 8
    f.text(x, y + 6, _number(lo), size=7.5, color=t["muted"])
    x += text_width(_number(lo), 7.5) + 4
    for i in range(30):
        f.rect(x + i * 2, y, 2.2, 7, fill=_ramp(ramp, i / 29))
    f.text(x + 65, y + 6, _number(hi), size=7.5, color=t["muted"])


def ego(d, t, w, h, title, vertex=None, hops=2, labels=12):
    """One vertex in the middle and its neighborhood in rings, one per hop."""
    if vertex is None:
        raise ValueError('"ego" needs vertex=...')
    if vertex not in d.at:
        raise KeyError(vertex)
    h = h or w * 0.92
    near, s = d.neighbors(), d.at[vertex]
    if d.g.directed:  # follow links both ways
        back = [[] for _ in near]
        for u, x in enumerate(near):
            for v in x:
                back[v].append(u)
        near = [sorted({*a, *b}) for a, b in zip(near, back)]
    rings, angle, seen = [[s]], {s: 0.0}, {s}
    for _ in range(hops):
        ring = []
        for u in rings[-1]:
            for v in near[u]:
                if v not in seen:
                    seen.add(v)
                    ring.append((u, v))
        if not ring:
            break
        # stay close to the neighbors in the ring before
        want = {}
        for _, v in ring:
            back = [angle[u] for u in near[v] if u in angle]
            want[v] = math.atan2(sum(map(math.sin, back)), sum(map(math.cos, back))) % (2 * math.pi)
        order = [v for _, v in ring] if len(rings) == 1 else sorted((v for _, v in ring), key=want.__getitem__)
        shift = want[order[0]] if len(rings) > 1 else -math.pi / 2
        for i, v in enumerate(order):
            angle[v] = shift + 2 * math.pi * i / len(order)
        rings.append(order)
    if len(seen) > MOST:
        raise ValueError(f"{len(seen):,} vertices are within {hops} hops; use a smaller hops")
    f = Figure(w, h, t["surface"])
    top = _titled(f, t, title, f"{len(seen) - 1} vertices within {len(rings) - 1} hop{'s' * (len(rings) > 2)} of {vertex}")
    cx, cy = w / 2, (top + h - 20) / 2
    reach = min(w / 2, (h - 20 - top) / 2) - 14
    at, hop = {}, {}
    for i, ring in enumerate(rings):
        radius = reach * i / max(1, len(rings) - 1)
        if i:
            f.circle(cx, cy, radius, stroke=t["grid"], width=0.8)
        for v in ring:
            at[v], hop[v] = (cx + radius * math.cos(angle[v]), cy + radius * math.sin(angle[v])), i
    colors = (t["series"][1], t["series"][0], *(t["other"],) * hops)
    for u in at:
        for v in near[u]:
            if u < v and v in at:
                inner = min(hop[u], hop[v]) == 0
                f.line(at[u], at[v], stroke=t["series"][0] if inner else t["link"], width=1 if inner else 0.6,
                       opacity=0.6 if inner else 0.35 if len(at) < 200 else 0.15)
    r = {v: 9 if v == s else 5 if hop[v] == 1 and len(rings[1]) < 60 else 3 if len(at) < 200 else 1.6 for v in at}
    for v in sorted(at, key=lambda v: -hop[v]):
        f.circle(*at[v], r[v], fill=colors[hop[v]], stroke=t["surface"], width=1, tip=f"{d.names[v]}: {len(near[v])} neighbors")
    order = sorted(at, key=lambda v: (hop[v], -len(near[v])))
    _labels(f, t, [(*at[v], r[v], d.names[v]) for v in order[:labels]], (2, top - 4, w - 2, h - 16))
    _key(f, t, 10, h - 8, [(colors[0], str(vertex)), (colors[1], "1 hop"), *([(colors[2], "Farther")] if len(rings) > 2 else [])], w - 10)
    return f


def path(d, t, w, h, title, source=None, target=None, positions=None):
    """A shortest path, on the network."""
    if source is None or target is None:
        raise ValueError('"path" needs source=... and target=...')
    d.small("path")
    found = d.g.shortest_path(source, target)
    if found is None:
        raise ValueError(f"no path from {source} to {target}")
    h = h or w * 0.8
    f = Figure(w, h, t["surface"])
    hops = len(found) - 1
    top = _titled(f, t, title, f"{source} to {target}: {hops} hop{'s' * (hops != 1)}")
    at = _positions(d, (14, top + 10, w - 14, h - 14), positions)
    big = len(d.names) > 500
    for u, v in d.links():
        f.line(at[u], at[v], stroke=t["link"], width=0.5, opacity=0.15 if big else 0.3)
    for p in at:
        f.circle(*p, 1.5 if big else 2.6, fill=t["other"])
    way = [d.at[v] for v in found]
    f.line(*(at[v] for v in way), stroke=t["series"][1], width=2.4)
    for v in way:
        f.circle(*at[v], 5, fill=t["series"][1], stroke=t["surface"], width=1.2, tip=str(d.names[v]))
    _labels(f, t, [(*at[v], 5, d.names[v]) for v in (way[0], way[-1], *way[1:-1])], (2, top - 4, w - 2, h - 2), 8)
    return f


def circle(d, t, w, h, title, labels=30):
    """Vertices around a circle, grouped by community, with links bent through the middle."""
    d.small("circle")
    member, sizes = d.groups()
    h = h or w
    f = Figure(w, h, t["surface"])
    top = _titled(f, t, title)
    degree, _ = d.score("degree")
    n = len(d.names)
    order = sorted(range(n), key=lambda v: (member[v], -degree[v]))
    named = set(sorted(range(n), key=lambda v: -degree[v])[:n if labels is True else labels])
    room = min(64, max((text_width(str(d.names[v]), 7) for v in named), default=0)) + 12
    cx, cy, radius = w / 2, (top + h - 20) / 2, min(w / 2, (h - 20 - top) / 2) - room
    gap = max(0.6, n / 100) if len(sizes) <= 20 else 0.1  # a break between communities, in vertices
    step = 2 * math.pi / (n + gap * len(sizes))
    palette, key = _community_colors(t, sizes)
    angle, a, start = {}, -math.pi / 2, None
    for i, v in enumerate(order):
        if i and member[v] != member[order[i - 1]]:
            a += gap * step
        angle[v] = a + step / 2
        a += step

    def spot(v, r):
        return cx + r * math.cos(angle[v]), cy + r * math.sin(angle[v])

    links = d.links()
    faint = 0.45 if len(links) < 500 else 0.2 if len(links) < 3000 else 0.08
    for u, v in links:
        (x0, y0), (x1, y1) = spot(u, radius - 4), spot(v, radius - 4)
        near = abs((angle[u] - angle[v] + math.pi) % (2 * math.pi) - math.pi) / math.pi
        pull = 0.75 - 0.6 * near  # neighbors on the circle bend less
        a0, b0, a1, b1 = (cx + (x0 - cx) * pull, cy + (y0 - cy) * pull, cx + (x1 - cx) * pull, cy + (y1 - cy) * pull)
        f.path([("M", x0, y0), ("C", a0, b0, a1, b1, x1, y1)], stroke=palette[member[u]] if member[u] == member[v] else t["link"], width=0.7, opacity=faint)
    # one band per community
    i = 0
    while i < n:
        j = i
        while j + 1 < n and member[order[j + 1]] == member[order[i]]:
            j += 1
        a0, a1 = angle[order[i]] - step * 0.45, angle[order[j]] + step * 0.45
        parts = max(1, math.ceil((a1 - a0) / 0.1))
        f.line(*((cx + radius * math.cos(a0 + (a1 - a0) * k / parts), cy + radius * math.sin(a0 + (a1 - a0) * k / parts)) for k in range(parts + 1)),
               stroke=palette[member[order[i]]], width=5, dash=(1e4, 1))
        i = j + 1
    for v in named:
        x, y = spot(v, radius + 6)
        turn, left = math.degrees(angle[v]), math.cos(angle[v]) < 0
        f.text(x - 2.4 * math.sin(angle[v]) * (-1 if left else 1), y + 2.4 * math.cos(angle[v]) * (-1 if left else 1), _short(d.names[v], 60, 7), size=7,
               color=t["ink"], anchor="end" if left else "start", angle=turn + 180 if left else turn)
    _key(f, t, 10, h - 8, key, w - 10)
    return f


def arc(d, t, w, h, title):
    """Vertices on a line, grouped by community, with links as arcs above it."""
    d.small("arc")
    member, sizes = d.groups()
    degree, _ = d.score("degree")
    n = len(d.names)
    order = sorted(range(n), key=lambda v: (member[v], -degree[v]))
    place = {v: i for i, v in enumerate(order)}
    links = d.links()
    f = Figure(w, h or 10, t["surface"])
    top = _titled(f, t, title)
    step = (w - 28) / max(1, n - 1)
    named = step >= 6.5
    room = max((text_width(_short(v, 70, 6.5), 6.5) for v in d.names), default=0) + 8 if named else 4
    rise = (h - top - room - 26) if h else w * 0.42
    f.height = h or top + rise + room + 26
    base = top + rise
    palette, key = _community_colors(t, sizes)
    longest = max((abs(place[u] - place[v]) for u, v in links), default=1)
    for u, v in links:
        a, b = sorted((place[u], place[v]))
        x0, x1 = 14 + a * step, 14 + b * step
        top_y = base - (rise - 8) * ((b - a) / longest) ** 0.8 * 4 / 3
        f.path([("M", x0, base), ("C", x0, top_y, x1, top_y, x1, base)], stroke=palette[member[u]] if member[u] == member[v] else t["link"],
               width=0.8, opacity=0.5 if len(links) < 500 else 0.25)
    r = _radii(degree, 1.2, max(1.6, min(4.5, step * 0.9)))
    for v in order:
        x = 14 + place[v] * step
        f.circle(x, base, r[v], fill=palette[member[v]], stroke=t["surface"], width=0.7, tip=f"{d.names[v]}: degree {_number(degree[v])}")
        if named:
            f.text(x + 2.2, base + 8, _short(d.names[v], 70, 6.5), size=6.5, color=t["ink"], anchor="end", angle=-90)
    _key(f, t, 10, f.height - 8, key, w - 10)
    return f


def matrix(d, t, w, h, title):
    """The adjacency matrix, ordered by community."""
    d.small("matrix")
    member, sizes = d.groups()
    degree, _ = d.score("degree")
    n = len(d.names)
    order = sorted(range(n), key=lambda v: (member[v], -degree[v]))
    place = {v: i for i, v in enumerate(order)}
    f = Figure(w, h or 10, t["surface"])
    top = _titled(f, t, title)
    side = min(w - 20, h - top - 22) if h else w - 20
    f.height = h or top + side + 22
    x0, cell = (w - side) / 2, side / n
    palette, key = _community_colors(t, sizes)
    f.rect(x0, top, side, side, stroke=t["axis"], width=0.6)
    at = 0
    for c, s in enumerate(sizes):
        if s > 1:
            f.rect(x0 + at * cell, top + at * cell, s * cell, s * cell, fill=palette[c], opacity=0.12)
        at += s
    dot = max(cell * 0.9, 0.5)
    marks = {}  # one path per color keeps the file small
    for u, v in d.links():
        c = palette[member[u]] if member[u] == member[v] else t["muted"]
        for a, b in ((u, v),) if d.g.directed else ((u, v), (v, u)):
            x, y = x0 + place[b] * cell, top + place[a] * cell
            marks.setdefault(c, []).extend((("M", x, y), ("L", x + dot, y), ("L", x + dot, y + dot), ("L", x, y + dot), ("Z",)))
    for c, p in marks.items():
        f.path(p, fill=c)
    _key(f, t, x0, f.height - 8, key, w - 10)
    return f


def cores(d, t, w, h, title, labels=8):
    """Vertices in rings by k-core: the densest core in the middle."""
    d.small("cores")
    core, _ = d.score("core_numbers")
    degree, _ = d.score("degree")
    h = h or w * 0.92
    f = Figure(w, h, t["surface"])
    top = _titled(f, t, title)
    levels = sorted({int(c) for c in core}, reverse=True)
    cx, cy, reach = w / 2, (top + h - 22) / 2, min(w / 2, (h - 22 - top) / 2) - 8
    r = _radii(degree, 1.8, 7 if len(core) < 200 else 4 if len(core) < 800 else 2)
    need = [sum(2 * r[v] + 1.5 for v in range(len(core)) if int(core[v]) == k) / (2 * math.pi) for k in levels]
    first = min(reach * 0.55, max(need[0], 8 if core.count(core[0]) > 1 else 0))
    radius = {k: first + (reach - first) * i / max(1, len(levels) - 1) for i, k in enumerate(levels)}
    shade = {k: _ramp(t["ramp"], (1 - i / max(1, len(levels) - 1)) * 0.85 + 0.15) for i, k in enumerate(levels)}
    near, angle, at = d.neighbors(), {}, {}
    for i, k in enumerate(levels):
        ring = [v for v in range(len(core)) if int(core[v]) == k]

        def want(v):
            back = [angle[u] for u in near[v] if u in angle]
            return math.atan2(sum(map(math.sin, back)), sum(map(math.cos, back))) % (2 * math.pi) if back else 0
        ring.sort(key=(lambda v: (want(v), v)) if i else (lambda v: -degree[v]))
        for j, v in enumerate(ring):
            angle[v] = 2 * math.pi * (j + 0.5 * (i % 2)) / len(ring) + (want(ring[0]) if i else 0)
        for v in ring:
            at[v] = cx + radius[k] * math.cos(angle[v]), cy + radius[k] * math.sin(angle[v])
        f.circle(cx, cy, radius[k], stroke=t["grid"], width=0.7)
    links = d.links()
    for u, v in links:
        f.line(at[u], at[v], stroke=t["link"], width=0.5, opacity=0.35 if len(links) < 500 else 0.12)
    order = sorted(at, key=lambda v: (-core[v], -degree[v]))
    for v in reversed(order):
        f.circle(*at[v], r[v], fill=shade[int(core[v])], stroke=t["surface"], width=0.7, tip=f"{d.names[v]}: core {int(core[v])}")
    _labels(f, t, [(*at[v], r[v], d.names[v]) for v in order[:labels]], (2, top - 4, w - 2, h - 20))
    _scale(f, t, 10, h - 14, "Core number", levels[-1], levels[0], [_ramp(t["ramp"], 0.15 + 0.85 * i / 6) for i in range(7)])
    return f


def two_sides(d, t, w, h, title):
    """A two-mode network as two columns."""
    d.small("two_sides")
    near = d.neighbors()
    links = d.links()
    both = [set(x) for x in near]
    for u, v in links:
        both[v].add(u)
    side = {}
    for s in range(len(near)):
        if s in side:
            continue
        side[s], queue = 0, [s]
        for u in queue:
            for v in both[u]:
                if v not in side:
                    side[v] = 1 - side[u]
                    queue.append(v)
                elif side[v] == side[u]:
                    raise ValueError("this network does not split into two sides")
    left, right = ([v for v in side if side[v] == s] for s in (0, 1))
    rank = {v: i / max(1, len(left) - 1) for i, v in enumerate(left)}
    for turn in range(24):  # move each vertex next to its neighbors
        this = right if turn % 2 == 0 else left
        want = {v: sum(rank[u] for u in both[v]) / max(1, len(both[v])) for v in this}
        this.sort(key=lambda v: (want[v], v))
        rank.update({v: i / max(1, len(this) - 1) for i, v in enumerate(this)})
    f = Figure(w, h or 10, t["surface"])
    top = _titled(f, t, title) + 6
    f.height = h or top + max(len(left), len(right)) * 13 + 14
    room = [min(110, max((text_width(str(d.names[v]), 8) for v in s), default=0)) + 16 for s in (left, right)]
    x = (room[0] + 8, w - room[1] - 8)
    at = {v: (x[side[v]], top + (f.height - top - 12) * (rank[v] if len(s) > 1 else 0.5)) for s in (left, right) for v in s}
    for u, v in links:
        (x0, y0), (x1, y1) = sorted((at[u], at[v]))
        m = (x0 + x1) / 2
        f.path([("M", x0, y0), ("C", m, y0, m, y1, x1, y1)], stroke=t["link"], width=0.8, opacity=0.45)
    r = _radii([len(both[v]) for v in range(len(near))], 2, 5.5)
    for v, p in at.items():
        f.circle(*p, r[v], fill=t["series"][side[v]], stroke=t["surface"], width=1, tip=f"{d.names[v]}: {len(both[v])} links")
        f.text(p[0] + (9 if side[v] else -9), p[1] + 2.8, _short(d.names[v], 110), color=t["ink"], anchor="start" if side[v] else "end")
    return f


# ---- charts

def _ccdf(values):
    """[(k, share of vertices with at least k)] for k > 0."""
    count = {}
    for v in values:
        count[int(v)] = count.get(int(v), 0) + 1
    out, left = [], len(values)
    for k in sorted(count):
        if k > 0:
            out.append((k, left / len(values)))
        left -= count[k]
    return out


def _curve(f, a, points, color, radius=2.2):
    """Dots, thinned where they would lie on top of each other."""
    last = None
    for k, p in points:
        x, y = a.at(k, p)
        if last is None or math.hypot(x - last[0], y - last[1]) > 1.2:
            f.circle(x, y, radius, fill=color, tip=f"degree {k:,} or more: {p:.3g}")
            last = x, y


def degrees(d, t, w, h, title, fit=True):
    """Share of vertices with at least k neighbors, on log scales, with a power-law fit."""
    h = h or w * 0.72
    f = Figure(w, h, t["surface"])
    points = _ccdf(d.score("degree")[0])
    if not points:
        raise ValueError("the graph has no links")
    power = d.g._value("powerlaw-fit") if fit else {}
    top = _titled(f, t, title, None if not fit else f"Power-law fit: exponent {power['gamma']:.2f}, from degree {int(power['d_min'])}")
    a = _Axes(f, t, (46, top + 6, w - 12, h - 32), (points[0][0], points[-1][0]), (points[-1][1], 1), "Degree k", "Vertices with degree k or more", (True, True), percent=True)
    _curve(f, a, points, t["series"][0])
    if fit:
        k0 = int(power["d_min"])
        p0 = next((p for k, p in points if k >= k0), None)
        if p0 and power["gamma"] > 1:
            slope = power["gamma"] - 1
            end = min(points[-1][0], k0 * (p0 / 10.0 ** a.y[0]) ** (1 / slope))
            f.line(a.at(k0, p0), a.at(end, p0 * (end / k0) ** -slope), stroke=t["muted"], width=1.5, dash=(6, 4))
    return f


def ranking(d, t, w, h, title, by="pagerank", top=15):
    """The highest-scoring vertices."""
    value, name = d.score(by)
    order = sorted(range(len(value)), key=lambda v: -value[v])[:top]
    f = Figure(w, h or 10, t["surface"])
    y = _titled(f, t, title, None if title else name) + 2
    row = (h - y - 8) / max(1, len(order)) if h else 15
    f.height = h or y + row * len(order) + 8
    room = min(w * 0.4, max((text_width(str(d.names[v]), 8) for v in order), default=0)) + 16
    most = max((value[v] for v in order), default=0) or 1
    for i, v in enumerate(order):
        thick = min(10, row * 0.66)
        long = max(0.5, (w - room - 48) * value[v] / most)
        mid = y + row * (i + 0.5)
        f.text(room - 6, mid + 2.8, _short(d.names[v], room - 16), color=t["ink"], anchor="end")
        f.rect(room, mid - thick / 2, long, thick, (0, 3, 3, 0), fill=t["series"][0], tip=f"{d.names[v]}: {value[v]:.6g}")
        f.text(room + long + 5, mid + 2.8, _number(value[v]), size=7.5, color=t["muted"])
    return f


def compare(d, t, w, h, title, x="degree", y="betweenness", labels=6):
    """Two measures against each other, one dot per vertex."""
    (a, xname), (b, yname) = d.score(x), d.score(y)
    h = h or w * 0.8
    f = Figure(w, h, t["surface"])
    rho = spearman(a, b)
    top = _titled(f, t, title, None if rho is None else f"Spearman rank correlation {rho:.2f}")
    axes = _Axes(f, t, (46, top + 6, w - 12, h - 32), (0, max(a)), (0, max(b)), xname, yname, xgrid=True)
    n = len(a)
    r = 4 if n < 300 else 2.5 if n < 3000 else 1.5
    spots, seen = [axes.at(p, q) for p, q in zip(a, b)], set()
    for v, p in enumerate(spots):
        k = round(p[0] * 2), round(p[1] * 2)
        if n > 3000 and k in seen:
            continue  # the same spot
        seen.add(k)
        f.circle(*p, r, fill=t["series"][0], opacity=0.75, stroke=t["surface"], width=0.8 if n < 3000 else 0.2,
                 tip=f"{d.names[v]}: {_number(a[v])}, {_number(b[v])}" if n < 3000 else None)
    # the leaders of both measures, in turn
    leaders = zip(sorted(range(n), key=lambda v: -a[v]), sorted(range(n), key=lambda v: -b[v]))
    order = list(dict.fromkeys(v for pair in leaders for v in pair))[:labels]
    _labels(f, t, [(*spots[v], r, d.names[v]) for v in order], (46, top, w - 2, h - 32))
    return f


_FIVE = ("degree", "pagerank", "betweenness", "closeness", "eigenvector")


def profile(d, t, w, h, title, measures=_FIVE, top=12):
    """The leading vertices on several measures at once."""
    values = [d.score(m) for m in measures]
    share = [[v / (max(s) or 1) for v in s] for s, _ in values]
    n = len(d.names)
    order = sorted(range(n), key=lambda v: -sum(s[v] for s in share))[:top]
    f = Figure(w, h or 10, t["surface"])
    y = _titled(f, t, title) + 14
    row = (h - y - 26) / max(1, len(order)) if h else 17
    f.height = h or y + row * len(order) + 26
    room = min(w * 0.35, max((text_width(str(d.names[v]), 8) for v in order), default=0)) + 16
    col = (w - room - 10) / len(values)
    for j, (_, name) in enumerate(values):
        f.text(room + col * (j + 0.5), y - 5, _short(name, col), size=7.5, color=t["muted"], anchor="middle")
    for i, v in enumerate(order):
        f.text(room - 6, y + row * (i + 0.5) + 2.8, _short(d.names[v], room - 16), color=t["ink"], anchor="end")
        for j, s in enumerate(share):
            c = _ramp((_mix(t["surface"], t["ramp"][0], 0.35), *t["ramp"]), s[v])
            f.rect(room + col * j + 1, y + row * i + 1, col - 2, row - 2, 2, fill=c, tip=f"{d.names[v]}, {values[j][1]}: {values[j][0][v]:.4g}")
            f.text(room + col * (j + 0.5), y + row * (i + 0.5) + 2.6, f"{s[v]:.2f}", size=7, color=_on(c), anchor="middle")
    f.text(10, f.height - 9, "Each measure as a share of its highest score", size=7.5, color=t["muted"])
    return f


def _on(color):
    """Black or white, whichever reads better on the color."""
    r, g, b = (int(color[i:i + 2], 16) / 255 for i in (1, 3, 5))
    light = sum(k * (c / 12.92 if c <= 0.04 else ((c + 0.055) / 1.055) ** 2.4) for k, c in ((0.2126, r), (0.7152, g), (0.0722, b)))
    return "#ffffff" if light < 0.19 else "#0b0b0b"


def correlation(d, t, w, h, title, measures=(*_FIVE, "clustering")):
    """How far the measures agree on who ranks high."""
    values = [d.score(m) for m in measures]
    k = len(values)
    f = Figure(w, h or 10, t["surface"])
    y = _titled(f, t, title) + 2
    room = max(text_width(name, 8) for _, name in values) + 16
    cell = (w - room - 10) / k
    row = (h - y - 30) / k if h else min(cell, 34)
    f.height = h or y + row * k + 30
    for i in range(k):
        f.text(room - 6, y + row * (i + 0.5) + 2.8, values[i][1], color=t["ink"], anchor="end")
        for j in range(i + 1):
            rho = 1.0 if i == j else spearman(values[i][0], values[j][0])
            c = t["middle"] if rho is None else _mix(t["middle"], t["high"] if rho > 0 else t["low"], abs(rho))
            f.rect(room + cell * j + 1, y + row * i + 1, cell - 2, row - 2, 2, fill=c)
            f.text(room + cell * (j + 0.5), y + row * (i + 0.5) + 2.8, "n/a" if rho is None else f"{rho:.2f}", color=_on(c), anchor="middle")
    small = max(6, min(7.5, 7.5 * (cell - 2) / max(text_width(name, 7.5) for _, name in values)))
    for j in range(k):
        f.text(room + cell * (j + 0.5), y + row * k + 10, _short(values[j][1], cell, small), size=small, color=t["muted"], anchor="middle")
    f.text(10, f.height - 7, "Spearman rank correlation", size=7.5, color=t["muted"])
    return f


def communities(d, t, w, h, title, top=12):
    """Sizes of the largest communities."""
    _, sizes = d.groups()
    shown = sizes[:top]
    f = Figure(w, h or w * 0.62, t["surface"])
    y = _titled(f, t, title, f"{len(sizes):,} communities, {d.undirected()._value('modularity-score', 'modularity_q'):.3f} modularity")
    a = _Axes(f, t, (46, y + 10, w - 12, f.height - 32), (0, 1), (0, max(shown)), "", "Vertices", xticks=False)
    col = (a.x1 - a.x0) / len(shown)
    for i, s in enumerate(shown):
        thick, (_, top_y) = min(24, col * 0.7), a.at(None, s)
        x = a.x0 + col * (i + 0.5)
        f.rect(x - thick / 2, top_y, thick, a.y1 - top_y, (3, 3, 0, 0), fill=t["series"][0], tip=f"community {i + 1}: {s:,} vertices")
        f.text(x, top_y - 3, _number(s), size=7.5, color=t["muted"], anchor="middle")
        f.text(x, a.y1 + 11, i + 1, size=7.5, color=t["muted"], anchor="middle")
    f.text((a.x0 + a.x1) / 2, a.y1 + 24, "Community" if len(sizes) <= top else f"Community (largest {top})", color=t["muted"], anchor="middle")
    return f


def mixing(d, t, w, h, title, top=8):
    """Where links go: within communities or between them."""
    member, sizes = d.groups()
    k = min(top, len(sizes))
    count, out = [[0] * k for _ in range(k)], [0] * k
    for u, x in enumerate(d.neighbors()):
        c = member[u]
        if c < k:
            out[c] += len(x)
            for v in x:
                if member[v] < k:
                    count[c][member[v]] += 1
    f = Figure(w, h or 10, t["surface"])
    y = _titled(f, t, title) + 14
    room = 78
    cell = (w - room - 10) / k
    row = (h - y - 22) / k if h else min(cell, 30)
    f.height = h or y + row * k + 22
    ramp = (_mix(t["surface"], t["ramp"][0], 0.35), *t["ramp"])
    for i in range(k):
        f.text(room - 6, y + row * (i + 0.5) + 2.8, f"Community {i + 1}", color=t["ink"], anchor="end")
        f.text(room + cell * (i + 0.5), y - 5, i + 1, size=7.5, color=t["muted"], anchor="middle")
        for j in range(k):
            s = count[i][j] / (out[i] or 1)
            c = _ramp(ramp, s)
            f.rect(room + cell * j + 1, y + row * i + 1, cell - 2, row - 2, 2, fill=c, tip=f"{count[i][j]:,} links")
            f.text(room + cell * (j + 0.5), y + row * (i + 0.5) + 2.6, f"{s:.0%}" if s == 0 or s >= 0.005 else "<1%", size=7.5, color=_on(c), anchor="middle")
    f.text(10, f.height - 8, "Share of each row's links that go to each community", size=7.5, color=t["muted"])
    return f


def robustness(d, t, w, h, title):
    """How the largest component shrinks as vertices are removed."""
    h = h or w * 0.72
    f = Figure(w, h, t["surface"])
    top = _titled(f, t, title)
    whole = 100 * d.g.components()["largest"] / max(1, len(d.names))
    lines = (("random", "Random vertices", 0), ("degree", "Highest degree first", 1), ("betweenness", "Highest betweenness first", 2))
    below = _key(f, t, 46, top + 8, [(t["series"][c], name) for _, name, c in lines], w - 8)
    a = _Axes(f, t, (46, below + 2, w - 12, h - 32), (0, 100), (0, 100), "Vertices removed (%)", "In the largest component (%)")
    for strategy, name, c in lines:
        points = [(0, whole)] + [(r["removed_pct"], 100 * r["lcc_fraction"]) for r in d.g.run("robustness", strategy=strategy)]
        f.line(*(a.at(*p) for p in points), stroke=t["series"][c], width=2)
        for p in points:
            f.circle(*a.at(*p), 3, fill=t["series"][c], stroke=t["surface"], width=1, tip=f"{name}, {p[0]:g}% removed: {p[1]:.1f}%")
    return f


def distances(d, t, w, h, title, sources=200):
    """How many hops apart two vertices are."""
    n = len(d.names)
    step = max(1, n // sources)
    picked = d.names[::step][:sources]
    count = {}
    for v in picked:
        for k in d.g._columns("bfs", from_=d.g._id(v))[1]:
            if k:
                count[int(k)] = count.get(int(k), 0) + 1
    if not count:
        raise ValueError("the graph has no links")
    total, far = sum(count.values()), max(count)
    f = Figure(w, h or w * 0.62, t["surface"])
    mean = sum(k * c for k, c in count.items()) / total
    y = _titled(f, t, title, f"{mean:.2f} hops on average" + (f", from {len(picked)} of {n:,} vertices" if len(picked) < n else ""))
    most = 100 * max(count.values()) / total
    a = _Axes(f, t, (46, y + 10, w - 12, f.height - 32), (0, 1), (0, most), "", "Pairs (%)", xticks=False)
    col = (a.x1 - a.x0) / far
    for k in range(1, far + 1):
        s, x = 100 * count.get(k, 0) / total, a.x0 + col * (k - 0.5)
        thick, top_y = min(24, col * 0.7), a.at(None, s)[1]
        if s:
            f.rect(x - thick / 2, top_y, thick, a.y1 - top_y, (3, 3, 0, 0), fill=t["series"][0], tip=f"{k} hops: {s:.2f}% of pairs")
        if k % max(1, math.ceil(far / 20)) == 0 or far <= 20:
            f.text(x, a.y1 + 11, k, size=7.5, color=t["muted"], anchor="middle")
    f.text((a.x0 + a.x1) / 2, a.y1 + 24, "Hops", color=t["muted"], anchor="middle")
    return f


def clustering(d, t, w, h, title):
    """Average clustering of vertices by their degree, on log scales."""
    value, degree = d.score("clustering")[0], d.score("degree")[0]
    groups = {}
    for k, c in zip(degree, value):
        if k > 1:
            groups.setdefault(int(k), []).append(c)
    points = [(k, sum(c) / len(c), len(c)) for k, c in sorted(groups.items())]
    shown = [p for p in points if p[1] > 0]
    if not shown:
        raise ValueError("the graph has no triangles")
    h = h or w * 0.72
    f = Figure(w, h, t["surface"])
    top = _titled(f, t, title, f"{sum(value) / len(value):.3f} on average over all vertices")
    a = _Axes(f, t, (46, top + 6, w - 12, h - 32), (shown[0][0], shown[-1][0]), (min(p[1] for p in shown), 1), "Degree k", "Average clustering", (True, True))
    r = _radii([math.sqrt(p[2]) for p in shown], 2, 5)
    for (k, c, m), q in zip(shown, r):
        f.circle(*a.at(k, c), q, fill=t["series"][0], opacity=0.75, stroke=t["surface"], width=0.6, tip=f"degree {k}: {c:.3f} over {m:,} vertices")
    return f


KINDS = {f.__name__: f for f in (network, ego, path, circle, arc, matrix, cores, two_sides, degrees, ranking, compare, profile, correlation,
                                 communities, mixing, robustness, distances, clustering)}


# ---- entry points

def _look(theme, width):
    if theme not in THEMES:
        raise ValueError(f"unknown theme {theme!r}: use one of {', '.join(THEMES)}")
    return THEMES[theme], 72 * (WIDTHS[width] if isinstance(width, str) else width)


def plot(g, kind="network", save=None, *, title=None, width="medium", height=None, theme="light", **options):
    """Draw a graph; see Graph.plot."""
    if kind not in KINDS:
        raise ValueError(f"unknown figure {kind!r}: use one of {', '.join(KINDS)}")
    t, w = _look(theme, width)
    f = KINDS[kind](_Data(g), t, w, height and height * 72, title, **options)
    return f.save(save) if save else f


def degree_distributions(graphs, save=None, *, title=None, width="medium", height=None, theme="light"):
    """Degree distributions of up to eight graphs in one chart. graphs: {name: graph}."""
    t, w = _look(theme, width)
    if not 1 <= len(graphs) <= 8:
        raise ValueError("pass one to eight graphs")
    h = height * 72 if height else w * 0.75
    f = Figure(w, h, t["surface"])
    curves = {name: _ccdf(list(g.degree().values())) for name, g in graphs.items()}
    if not all(curves.values()):
        raise ValueError("a graph has no links")
    top = _titled(f, t, title)
    below = _key(f, t, 46, top + 8, [(t["series"][i], str(name)) for i, name in enumerate(curves)], w - 8)
    every = [p for c in curves.values() for p in c]
    a = _Axes(f, t, (46, below + 2, w - 12, h - 32), (min(k for k, _ in every), max(k for k, _ in every)), (min(p for _, p in every), 1),
              "Degree k", "Vertices with degree k or more", (True, True), percent=True)
    for i, c in enumerate(curves.values()):
        _curve(f, a, c, t["series"][i], 1.8)
    return f.save(save) if save else f


def panel(figures, save=None, *, columns=2, letters=True, gap=0.12):
    """Several figures side by side in one file, lettered (a), (b), ..."""
    figures = list(figures)
    if not figures:
        raise ValueError("pass at least one figure")
    rows = [figures[i:i + columns] for i in range(0, len(figures), columns)]
    gap, head = gap * 72, 15 if letters else 0
    wide = [max(r[c].width for r in rows if c < len(r)) for c in range(min(columns, len(figures)))]
    f = Figure(sum(wide) + gap * (len(wide) - 1), sum(max(x.height for x in r) + head for r in rows) + gap * (len(rows) - 1), figures[0].surface)
    ink = next((t["ink"] for t in THEMES.values() if t["surface"] == f.surface), "#191919")
    y = i = 0
    for r in rows:
        x = 0
        for c, part in enumerate(r):
            if letters:
                f.text(x + 10, y + 12, f"({chr(97 + i % 26)})", size=10, bold=True, color=ink)
            f.place(part, x, y + head)
            x += wide[c] + gap
            i += 1
        y += max(p.height for p in r) + head + gap
    return f.save(save) if save else f
