"""Every figure is drawn, is valid SVG and PDF, and stays inside its page."""
import math
import re
import xml.etree.ElementTree as ET
import zlib

import pytest

import bloodgraph as bg
from bloodgraph import figures

EDGES = [(a, b) for a in range(6) for b in range(a)] + [(a, b) for a in range(10, 15) for b in range(10, a)] + [(5, 10), (14, 20), (20, 21)]
OPTIONS = {"ego": {"vertex": 5}, "path": {"source": 0, "target": 21}}


def graph(kind, directed=False):
    if kind == "two_sides":
        return bg.Graph([(f"person {i}", f"event {i * j % 5}") for i in range(8) for j in range(1, 4)])
    return bg.Graph(EDGES, directed=directed)


def check(figure):
    root = ET.fromstring(figure.svg())
    w, h = figure.width, figure.height
    assert w > 0 and h > 0 and "nan" not in figure.svg()
    for x in root.iter("{http://www.w3.org/2000/svg}text"):
        assert -1 <= float(x.get("x")) <= w + 1 and -1 <= float(x.get("y")) <= h + 1, x.text
    pdf = figure.pdf()
    assert pdf.startswith(b"%PDF-1.4") and pdf.endswith(b"%%EOF\n")
    start = int(re.search(rb"startxref\n(\d+)", pdf)[1])
    assert pdf[start:start + 4] == b"xref"
    for i, at in enumerate(re.findall(rb"(\d{10}) 00000 n", pdf), 1):
        assert pdf[int(at):].startswith(b"%d 0 obj" % i)
    drawn = zlib.decompress(re.search(rb"stream\n(.*)\nendstream", pdf, re.S)[1])
    assert b"nan" not in drawn and drawn.count(b"q ") == drawn.count(b" Q") + drawn.count(b"\nQ")


@pytest.mark.parametrize("theme", ["light", "dark"])
@pytest.mark.parametrize("kind", figures.KINDS)
def test_every_figure(kind, theme):
    g = graph(kind)
    check(g.plot(kind, theme=theme, title="A title", **OPTIONS.get(kind, {})))
    check(g.plot(kind, width="column", height=3, **OPTIONS.get(kind, {})))


@pytest.mark.parametrize("kind", [k for k in figures.KINDS if k != "two_sides"])
def test_directed(kind):
    check(graph(kind, True).plot(kind, **{**OPTIONS.get(kind, {}), **({"source": 14, "target": 21} if kind == "path" else {})}))


@pytest.mark.parametrize("kind", ["network", "circle", "arc", "matrix", "cores", "degrees", "ranking", "compare", "profile", "correlation",
                                  "communities", "mixing", "robustness", "distances"])
def test_one_link(kind):
    check(bg.Graph([("a", "b")]).plot(kind))


def test_files(tmp_path):
    g = graph("network")
    g.plot("network", tmp_path / "a.pdf")
    g.plot("degrees", str(tmp_path / "a.svg"))
    assert (tmp_path / "a.pdf").read_bytes()[:4] == b"%PDF"
    assert (tmp_path / "a.svg").read_text(encoding="utf-8").startswith("<svg")
    with pytest.raises(ValueError, match="svg or .pdf"):
        g.plot("network", tmp_path / "a.png")


def test_names_are_escaped():
    g = bg.Graph([("<a> & (b)", "c\\d"), ("c\\d", "Zoë")])
    f = g.plot("network")
    check(f)
    assert "&lt;a&gt; &amp; (b)" in f.svg()
    check(g.plot("ranking", by="degree"))


def test_wrong_input():
    g = graph("network")
    for call, error in ((lambda: g.plot("pie"), ValueError), (lambda: g.plot("ego"), ValueError), (lambda: g.plot("ego", vertex=99), KeyError),
                        (lambda: g.plot("ranking", by="fame"), ValueError), (lambda: g.plot(theme="pink"), ValueError),
                        (lambda: g.plot("two_sides"), ValueError), (lambda: g.plot("path", source=0), ValueError),
                        (lambda: bg.Graph().plot(), ValueError)):
        with pytest.raises(error):
            call()


def test_panel_and_distributions(tmp_path):
    g = graph("network")
    check(figures.panel([g.plot(k, width="column") for k in ("network", "ranking", "degrees")], tmp_path / "p.pdf"))
    check(figures.degree_distributions({"one": g, "two": bg.Graph(EDGES[:12])}))


def test_values_shown_are_right():
    g = graph("network")
    assert figures.spearman([1, 2, 3, 4], [10, 20, 30, 40]) == pytest.approx(1)
    assert figures.spearman([1, 2, 3], [3, 2, 1]) == pytest.approx(-1)
    assert figures.spearman([1, 2, 2, 3], [1, 3, 2, 4]) == pytest.approx(0.9486833)
    assert figures._ccdf([0, 1, 1, 2]) == [(1, 0.75), (2, 0.25)]
    svg = g.plot("distances").svg()
    hops = [d for v in g.pagerank() for d in g.distances(v).values() if d]
    assert f"{sum(hops) / len(hops):.2f} hops on average" in svg


def test_layout_separates_groups():
    g = graph("network")
    _, x, y = g._columns("layout")
    at = dict(zip(g._all_names(), zip(x, y)))
    inside = [math.dist(at[a], at[b]) for a in range(6) for b in range(a)]
    across = [math.dist(at[a], at[b]) for a in range(6) for b in range(11, 15)]
    assert max(inside) < min(across)
    assert list(x) == list(g._columns("layout")[1])
