#!/bin/bash
# Install a released version from PyPI, as a user would, and use it.
# usage: check_install.sh VERSION
set -e
for try in $(seq 1 20); do  # a new file takes a moment to appear
  python -m pip install --no-cache-dir --only-binary :all: "bloodgraph==$1" networkx && break
  [ "$try" = 20 ] && { echo "::error title=pip install::bloodgraph $1 does not install here"; exit 1; }
  sleep 15
done
cd "$(mktemp -d)"
test "$(bloodgraph --version | tr -d '\r')" = "bloodgraph $1"
python - <<'P'
import platform, sys
import networkx as nx, bloodgraph as bg
G = nx.karate_club_graph()
g = bg.from_networkx(G)
assert g.triangles() == 45
assert g.vertex_triangles(threads=2) == nx.triangles(G)
rank = g.pagerank(threads=2)  # NetworkX at tol=1e-12 gives these
assert abs(rank[33] - 0.10091918) < 1e-6 and abs(rank[0] - 0.09699729) < 1e-6 and abs(sum(rank.values()) - 1) < 1e-9
print("works on", platform.platform(), platform.machine(), sys.version.split()[0])
P
