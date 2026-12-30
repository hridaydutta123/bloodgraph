---
description: "Interactive HTML and publication-ready SVG, with no dependencies."
---

# Visualizing

Figures for papers from Python, and an interactive viewer and quick SVGs from the command line. None of
them needs another package.

## Figures from Python

```python
import bloodgraph as bg

g = bg.read("lesmis.csv")
g.plot("network", "figure.pdf")
```

The [gallery](../gallery.md) shows all 18 kinds with their code, sizes and colors.

## Interactive viewer

```console
$ bloodgraph visualize net.bgraph -o net.html
```

Open `net.html` in any browser. Features: force-directed layout,
Okabe–Ito colorblind-safe community palette (communities detected
automatically), curved edges, zoom and pan. It is one file that works offline, so you can send it to a
colleague. On a million-vertex graph the
viewer streams; see [scale](scale.md).

## Publication SVG

```console
$ bloodgraph visualize net.bgraph --svg -o net.svg
```

A static force-directed (Fruchterman–Reingold) figure for papers and slide decks. Karate Club:

![Karate Club SVG](../img/karate_fresh.svg)

## Degree-distribution figure

The two-panel publication figure: P(k) histogram on top, log-log CCDF
below:

```console
$ bloodgraph degree-distribution ba.bgraph --svg -o dist.svg
```

![Degree distribution](../img/ba_degree_dist.svg)

## Web-visualizer exports

For graphs beyond ~100k vertices, or when you want a specific JS stack:

```console
$ bloodgraph export net.bgraph -o net.json      # node-link JSON: Cytoscape.js, D3
$ bloodgraph export net.bgraph -o net.graphml   # Gephi, Cytoscape
```

![Karate club in Cytoscape](../img/karate_cytoscape.png)

`net.json` loads directly into Cytoscape.js, D3 (force or hive plots),
and `nx.node_link_graph`, with the same round-trip losslessness as every export.

!!! tip "Headless servers"
    The SVG and HTML renderers are pure text output: no GPU, no X server,
    and no browser needed to produce them. Render on the cluster, view on
    your laptop.
