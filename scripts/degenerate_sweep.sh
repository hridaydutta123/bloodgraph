#!/usr/bin/env bash
# Degenerate-input sweep: run every command against degenerate graphs and
# flag anything that exits outside 0-3 or prints a "blood trap" (crash).
# Usage: scripts/degenerate_sweep.sh [DIR_OF_FIXTURES]
# Exits 1 if any command crashed (trap / signal / bad exit code).
set -u
BG=${BG:-./bloodgraph}
DIR=${1:-$(mktemp -d)}

if [ ! -f "$DIR/empty.bgraph" ]; then
  echo "fixtures missing in $DIR — expected *.bgraph from docs/tests" >&2
  exit 2
fi

# every command with its minimal required arguments (no fixtures needed
# beyond the .bgraph under test); args with @V/@W need vertex ids we only
# try on fixtures large enough (disc, n=6)
CMDS=(
  "info" "stats" "degree" "degree --centrality" "pagerank" "hits" "eigenvector"
  "katz" "closeness" "harmonic" "kcore" "strength" "constraint"
  "average-neighbor-degree" "components" "triangles" "clustering" "transitivity"
  "density" "assortativity" "reciprocity" "dyad-census" "triad-census"
  "diameter --approximate" "radius" "center" "periphery" "eccentricity"
  "average-path-length" "wiener-index" "efficiency" "small-world"
  "spectral-radius" "powerlaw-fit" "degree-distribution" "rich-club"
  "reachability" "edges" "articulation" "bridges" "robustness"
  "modularity-score" "conductance" "coverage"
  "communities" "communities --algorithm greedy" "communities --algorithm label-prop"
  "strongly-connected" "has-cycle" "mst" "link-score --from 0 --to 1"
  "shortest-path --from 0 --to 1" "dijkstra --from 0" "neighbors --from 0"
  "max-flow --from 0 --to 1" "coloring" "independent-set" "matching"
  "vertex-cover" "analyze --algorithms degree,triangles" "plan --algorithm pagerank"
  "filter --min-degree 1 -o /tmp/sweep-filter.bgraph"
  "sample --vertices 2 -o /tmp/sweep-sample.bgraph"
  "visualize --svg -o /tmp/sweep.svg"
  "report"
  "report --html -o /tmp/sweep-report.html"
)
DIRECTED_CMDS=( "strongly-connected" "has-cycle" "triad-census" "dyad-census" "reciprocity" )
# directed-only commands on the directed fixture set; the sweep runs all
# commands on all fixtures anyway — direction mismatches must exit 1/3, not crash

crashes=0
total=0
for fx in "$DIR"/*.bgraph; do
  name=$(basename "$fx" .bgraph)
  for c in "${CMDS[@]}"; do
    total=$((total+1))
    out=$("$BG" $c "$fx" 2>&1); rc=$?
    if echo "$out" | grep -q 'blood trap'; then
      echo "TRAP  [$name] $c (exit $rc): $(echo "$out" | head -1)"
      crashes=$((crashes+1))
    elif [ "$rc" -gt 3 ]; then
      echo "EXIT  [$name] $c exit=$rc: $(echo "$out" | head -1)"
      crashes=$((crashes+1))
    fi
  done
done

echo "----"
echo "$total command/fixture pairs swept, $crashes crashes"
[ "$crashes" -eq 0 ]
