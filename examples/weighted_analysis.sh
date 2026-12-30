#!/bin/sh
# Weighted-graph workflow: import weighted CSV, weight-aware metrics, export.
set -eu
BG=${BG:-bloodgraph}
TMP=$(mktemp -d)
printf 'a,b,4\nb,c,2\nc,d,7\nd,a,1\na,c,3\nc,e,5\n' > "$TMP/w.csv"
$BG import "$TMP/w.csv" -o "$TMP/w.bgraph"
echo "== weight-aware PageRank (edge weights scale influence)"
$BG pagerank "$TMP/w.bgraph" --weighted --format csv
echo "== weighted Dijkstra from a"
$BG dijkstra "$TMP/w.bgraph" --from a --format csv
echo "== min-cut a -> c"
$BG max-flow "$TMP/w.bgraph" --from a --to c --format json
echo "== roundtrip: export to NetworkX and back"
$BG export "$TMP/w.bgraph" -o "$TMP/w.json"
echo "wrote $TMP/w.json"
