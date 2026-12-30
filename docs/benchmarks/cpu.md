---
description: "BloodGraph against NetworKit, graph-tool, igraph, rustworkx and NetworkX."
---

# Compared with CPU libraries

<!-- bench:summary -->

Every engine ran the same six analyses on the same 11 networks, on the same PC. Each library
gets its best thread count.

## Speed at a glance

How many times faster BloodGraph is than the best of NetworKit, graph-tool, igraph, rustworkx
and NetworkX.

<!-- bench:grid cpu -->

NetworKit is within 5% at k-core on Amazon and Barabási–Albert. Treat those two as ties.

## Results by dataset

Open a dataset to see every library. All plots share one logarithmic axis, so each gridline
is 10 times slower than the one before it. Further left is faster. "n/a" means the library
has no matching function; NetworkX and rustworkx were not run on the larger graphs.

### Social networks

<!-- bench:panels social -->

### Synthetic graphs

<!-- bench:panels synthetic -->

### More real networks

These six were added after BloodGraph had been optimized on the five above. In that first
run, with the code frozen, it won 33 of 36 tests. PageRank, k-core and components were then
improved, partly using these networks. The results below are from the improved version.

<!-- bench:panels heldout -->

## From a text file to an answer

A complete run on LiveJournal: start the program, read the 500 MB edge list, analyze it
and exit. Shorter is better.

<!-- bench:jobs livejournal cpu -->

??? note "The same runs on YouTube"

    <!-- bench:jobs youtube cpu -->

## Using more cores

Time on LiveJournal with 1, 8, 16 and 28 threads, on a logarithmic scale. Lower is faster.

<!-- bench:scaling livejournal -->

## One thread each

Every library limited to a single thread.

<!-- bench:single -->

## Community quality

Louvain is a heuristic, so its tables also show modularity (Q, higher is better). BloodGraph and
NetworKit are level: over six runs each, BloodGraph averages slightly higher on LiveJournal and
the grid, and about 0.001 lower on YouTube and Barabási–Albert. The other datasets were scored
from single runs.

Datasets, rules and scripts: [How we test](method.md).
