## Layout benchmark (best of 3, 2026-12-27)

| nodes | arcs | BloodGraph (load+FR+svg) | NetworkX spring | igraph FR |
|---|---|---|---|---|
| 500 | 4945 | 0.0200 s | 0.7280 s | 0.0200 s |
| 2000 | 19945 | 0.4959 s | 9.2176 s | 0.3546 s |
| 5000 | 49945 | 3.1056 s | 41.2280 s | 2.2040 s |

BloodGraph timing includes process launch, .bgraph load, 60-iteration
Fruchterman-Reingold in pure Blood, and SVG emission.

## Layout benchmark (best of 3, 2026-12-27)

| nodes | arcs | BloodGraph (load+FR+svg) | NetworkX spring | igraph FR |
|---|---|---|---|---|
| 500 | 4945 | 0.0400 s | 0.7800 s | 0.0200 s |
| 2000 | 19945 | 0.4842 s | 8.4365 s | 0.2560 s |
| 5000 | 49945 | 3.1356 s | 39.3320 s | 1.8560 s |

BloodGraph timing includes process launch, .bgraph load, 60-iteration
Fruchterman-Reingold in pure Blood, and SVG emission.

## Cytoscape.js cose (headless chromium, animate=false, numIter=60)


## Cytoscape.js cose (headless chromium, animate=false, numIter=60)

- n=500 arcs=4945: 0.6801 s
- n=2000 arcs=19945: 7.6619 s
- n=5000 arcs=49945: 45.6560 s

## Cytoscape.js cose (headless chromium, animate=false, numIter=60)

- n=500 arcs≈4945: 0.68 s
- n=2000 arcs≈19945: 7.66 s
- n=5000 arcs≈49945: 45.66 s

(BloodGraph `visualize --svg` on the same fixtures — includes process launch,
.bgraph load, 60-iteration FR in pure Blood, SVG emission — recorded in the
table above: 0.04 s / 0.50 s / 3.14 s.)
