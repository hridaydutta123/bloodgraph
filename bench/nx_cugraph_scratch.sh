#!/bin/bash
# From a text edge list to PageRank in a Python dict, new process each time.
# usage: nx_cugraph_scratch.sh EDGES.txt   (needs PY with bloodgraph, GPU_PY with nx-cugraph)
f=$(readlink -f "$1")
for i in 1 2 3; do
  /usr/bin/time -f "bloodgraph %e s" "$PY" -c "
import sys, bloodgraph as bg
print(len(bg.read(sys.argv[1], directed=True, threads=28).pagerank(threads=28)))" "$f"
  (cd / && /usr/bin/time -f "nx-cugraph %e s" "$GPU_PY" -c "
import sys, cudf, networkx as nx, nx_cugraph as nxcg
e = cudf.read_csv(sys.argv[1], sep='\t', comment='#', names=['a', 'b'], dtype=['int32', 'int32'])
G = nxcg.from_pandas_edgelist(e, 'a', 'b', create_using=nxcg.DiGraph)
print(len(nx.pagerank(G, backend='cugraph')))" "$f" 2>&1 | tail -2)
done
