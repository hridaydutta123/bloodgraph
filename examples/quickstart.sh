#!/bin/sh
# End-to-end BloodGraph tutorial. Run from anywhere; uses /tmp for outputs.
set -eu
BG=${BG:-bloodgraph}
TMP=$(mktemp -d)
echo "== 1. Generate a scale-free network (Barabasi-Albert, 100k nodes)"
$BG generate --model barabasi-albert --nodes 100000 --m 5 --seed 42 -o "$TMP/net.bgraph"
echo "== 2. Overview"
$BG info "$TMP/net.bgraph"
echo "== 3. Key metrics"
$BG stats "$TMP/net.bgraph"
$BG pagerank "$TMP/net.bgraph" --top 5
$BG kcore "$TMP/net.bgraph" --top 5
$BG communities "$TMP/net.bgraph" --algorithm louvain --format csv | head -6
echo "== 4. Visualize (open net.html in a browser)"
$BG visualize "$TMP/net.bgraph" -o "$TMP/net.html"
echo "== 5. Export to NetworkX"
$BG export "$TMP/net.bgraph" -o "$TMP/net.json"
python3 -c "import networkx as nx, json; print('nx nodes:', nx.node_link_graph(json.load(open('$TMP/net.json'))).number_of_nodes())" 2>/dev/null || echo "(networkx not installed — skipping python check)"
echo "Done. Outputs in $TMP"
