---
description: "Figures you can make yourself, with the command behind each one."
hide:
  - navigation
---

# Examples gallery

Every figure here is produced by the commands shown,
from the repo fixtures.

## Karate Club

The 34-vertex Zachary Karate Club graph, rendered with the built-in SVG
renderer. Colors are the four Louvain communities, in the Okabe–Ito palette:

![Karate Club, colored by Louvain community](img/karate.svg)

```console
$ bloodgraph visualize karate.bgraph --svg -o karate.svg
```

## The full Cytoscape pipeline

BloodGraph's node-link JSON export loading into Cytoscape.js:

![Karate in Cytoscape](img/karate_cytoscape.png)

```console
$ bloodgraph export karate.bgraph -o karate.json
```

## Degree distribution figure

Barabási–Albert (n=200, m=2), the two-panel P(k) + log-log CCDF figure:

![Degree distribution](img/degree_distribution.png)

```console
$ bloodgraph degree-distribution ba.bgraph --svg -o dist.svg
$ bloodgraph powerlaw-fit ba.bgraph
```

## Runnable scripts

The repo ships two runnable tours (`examples/`):

- `examples/quickstart.sh`: the 100k-node end-to-end tour
  ([tutorial version](tutorials/quickstart.md))
- `examples/weighted_analysis.sh`: the weighted-network workflow
  ([tutorial version](tutorials/weighted.md))
