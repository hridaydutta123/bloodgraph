---
description: "How BloodGraph compares with six other engines, on graphs of up to 117 million edges."
hide:
  - navigation
---

# Benchmarks

<!-- bench:summary -->

Each engine ran the same six analyses on the same graphs, on one desktop PC with an
Intel i7-14700 and an NVIDIA RTX 4060. BloodGraph uses only the CPU.

## Speed at a glance

### Against the fastest CPU library

How many times faster BloodGraph is than the best of NetworKit, graph-tool, igraph,
rustworkx and NetworkX. Every engine gets its best thread count.

<!-- bench:grid cpu -->

### Against a GPU

The same comparison with NVIDIA cuGraph on an RTX 4060 with 8 GB of memory, an entry-level
card. Expect a larger GPU to do better, above all on the big graphs.

On [NVIDIA's own nx-cugraph benchmark](nx-cugraph.md), which covers more algorithms and times
whole Python calls, the GPU is ahead in most tests.

<!-- bench:grid gpu -->

## Datasets

<!-- bench:datasets -->

Vertex counts include ids that a source file skips.

## Results by dataset

Open a dataset to see every engine. All plots share one logarithmic axis, so each gridline
is 10 times slower than the one before it. Further left is faster. "n/a" means the library
has no matching function; NetworkX and rustworkx were not run on the larger graphs.

### Social networks

<!-- bench:panels social -->

### Synthetic graphs

<!-- bench:panels synthetic -->

### More real networks

These six were added after BloodGraph had been optimized on the five above. In that first
run, with the code frozen, it won 33 of 36 tests against CPU libraries. PageRank, k-core and components were then improved, partly using these networks. The results
below are from the improved version.

<!-- bench:panels heldout -->

## Using more cores

Time on LiveJournal with 1, 8, 16 and 28 threads, on a logarithmic scale. Lower is faster.

<!-- bench:scaling livejournal -->

## From a text file to an answer

A complete run on LiveJournal: start the program, read the 500 MB edge list, analyze it
and exit. Shorter is better. Memory is system RAM; cuGraph uses GPU memory on top of it.

<!-- bench:jobs livejournal -->

??? note "The same runs on YouTube"

    <!-- bench:jobs youtube -->

## One thread each

Every CPU library limited to a single thread. cuGraph still uses the whole GPU, and is
faster than single-threaded BloodGraph in most of these tests.

<!-- bench:single -->

## Good to know

- **Ties.** Results within about 5% of each other are marked as ties in the grids. Treat
  them as equal. NetworKit ties at k-core on Amazon and Barabási–Albert.
- **Community quality.** Louvain is a heuristic, so its tables also show modularity (Q,
  higher is better). BloodGraph and NetworKit are level: over six runs each, BloodGraph
  averages slightly higher on LiveJournal and the grid, and about 0.001 lower on YouTube
  and Barabási–Albert. The other datasets were scored from single runs.
- **Tuning.** BloodGraph was optimized using the social and synthetic datasets, and its
  PageRank, k-core and components also using the other six. The CPU libraries ran as released, with default settings.
- **Hardware.** These are results from one machine.

??? note "How we measured"

    - Compute time with the graph already in memory, best of up to three runs. Limit: 300 s.
    - Every engine gets the same edges, read as undirected and without duplicates. Libraries that run in parallel were tried with 1, 8,
      16 and 28 threads (Orkut: 8, 16 and 28), and the best result counts.
    - Component counts, core numbers and triangle counts are identical across all engines
      that finished. PageRank agrees with a high-precision reference to 1e-7.
    - Vertex counts include unused numbers below the largest id in the file, for every
      engine alike. com-DBLP, for example, has 317,080 vertices with edges.
    - Betweenness is estimated from 16 source vertices. NetworKit, NetworkX and cuGraph
      choose their own sources, and these scores were not cross-checked at this scale.
    - cuGraph uses a 6.5 GB memory pool, as RAPIDS recommends. Its PageRank ran with 32- and
      64-bit weights, and the faster run within the error limit counts. On LiveJournal the 32-bit
      run took 0.275 s and just missed the limit (1.1e-7).
    - Until 30 December 2026 this page showed cuGraph without the memory pool, which made it
      look slower than it is. The text-file runs above still use the old setup.
    - cuGraph times leave out copying the graph to the GPU. Orkut does not fit in 8 GB, and
      that is not counted as a win.

    [Raw data](https://github.com/hridaydutta123/bloodgraph/tree/master/bench/results) and
    [the full report](https://github.com/hridaydutta123/bloodgraph/blob/master/bench/SCALE_RESULTS.md).

## Run it yourself

```console
$ python3 bench/scale_bench.py kernel --out results.jsonl net.bgraph
$ python3 bench/scale_report.py
$ python3 bench/crosscheck.py
```

Older results are in
[RESULTS.md](https://github.com/hridaydutta123/bloodgraph/blob/master/bench/RESULTS.md) and
[FULL_RESULTS.md](https://github.com/hridaydutta123/bloodgraph/blob/master/bench/FULL_RESULTS.md).
