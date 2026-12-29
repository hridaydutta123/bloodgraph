---
description: "Interactive HTML and publication-ready SVG, with no dependencies."
---

# Visualizing

Two renderers, zero dependencies: an interactive HTML viewer and a
publication-ready SVG.

## Interactive viewer

```console
$ bloodgraph visualize net.bgraph -o net.html
```

Open `net.html` in any browser. Features: force-directed layout,
Okabe–Ito colorblind-safe community palette (communities detected
automatically), curved edges, zoom and pan. On a million-vertex graph the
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
$ bloodgraph export net.bgraph -o net.json     # node-link JSON
```

`net.json` loads directly into Cytoscape.js, D3 (force or hive plots),
and `nx.node_link_graph`, with the same round-trip losslessness as every export.

!!! tip "Headless servers"
    The SVG and HTML renderers are pure text output: no GPU, no X server,
    and no browser needed to produce them. Render on the cluster, view on
    your laptop.
