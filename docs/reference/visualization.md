---
description: "Render any graph to HTML or SVG."
---

# Visualization

## `visualize`

```
visualize <g.bgraph> [-o out.html] [--svg -o out.svg]
```

Two renderers:

| Mode | Output | Use |
|---|---|---|
| default | interactive HTML (force-directed, zoom/pan, community colors) | exploration |
| `--svg` | static publication figure (Fruchterman–Reingold) | papers, slides |

Details:

- Communities are detected (Louvain) and colored with the Okabe–Ito
  colorblind-safe palette.
- Edges are curved; weights modulate stroke where present.
- Pure text output: no GPU, no X server, and no browser required to produce it.
- Scales to large graphs (the HTML viewer streams).

**nx**: `nx.draw_spring` / Gephi territory. BloodGraph does it with zero
Python and zero dependencies.

```console
$ bloodgraph visualize k.bgraph --svg -o karate.svg
wrote SVG (FR layout, 34 vertices) -> karate.svg
```

![Karate Club](../img/karate_fresh.svg)

## `layout`

```
layout <g.bgraph> [--format csv]
```

x and y of every vertex, to draw the network with your own tools. Force-directed and repeatable: the
same graph always gets the same layout. Up to 20,000 vertices.

## `degree-distribution --svg`

```
degree-distribution <g.bgraph> --svg -o dist.svg
```

Two-panel publication figure: the P(k) histogram and the log-log CCDF,
the standard power-law diagnostic pair.

![Degree distribution figure](../img/ba_degree_dist.svg)
