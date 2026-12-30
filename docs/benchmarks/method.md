---
description: "Hardware, datasets, rules, correctness checks and scripts behind every number."
---

# How we test

## Hardware

One desktop PC: Intel i7-14700 (28 threads), 30 GB of memory, NVIDIA RTX 4060 with 8 GB. Results on
other machines will differ.

## Datasets

The 11 networks used against the CPU libraries and cuGraph:

<!-- bench:datasets -->

Vertex counts include unused numbers below the largest id in the file, for every engine alike.
com-DBLP, for example, has 317,080 vertices with edges.

The nx-cugraph test uses NVIDIA's four networks: netscience, amazon0302, cit-Patents and
soc-LiveJournal1.

## Rules: CPU libraries and cuGraph

- Compute time with the graph already in memory, best of up to three runs. Limit: 300 s.
- Every engine gets the same edges, read as undirected and without duplicates. Libraries that run in
  parallel were tried with 1, 8, 16 and 28 threads (Orkut: 8, 16 and 28), and the best result counts.
- The CPU libraries ran as released, with default settings. BloodGraph was optimized using the social
  and synthetic datasets, and its PageRank, k-core and components also using the other six.
- Results within about 5% are marked as ties in the grids. Treat them as equal.
- Betweenness is estimated from 16 source vertices. NetworKit, NetworkX and cuGraph choose their own
  sources, and these scores were not cross-checked at this scale.
- cuGraph uses a 6.5 GB memory pool, as RAPIDS recommends. Its PageRank ran with 32- and 64-bit
  weights, and the faster run within the error limit counts. On LiveJournal the 32-bit run took 0.275 s
  and just missed the limit (1.1e-7).
- Until 30 December 2026 we showed cuGraph without the memory pool, which made it look slower than it
  is. The text-file runs still use the old setup.
- cuGraph times leave out copying the graph to the GPU.

## Rules: nx-cugraph

- As NVIDIA does: one warm-up, then the time from the Python call until its Python result exists.
  We take the median of the next three runs (two for calls over about 7 seconds).
- We used nx-cugraph 26.10. The GPU has the graph in memory already. BloodGraph starts and reads its
  file on every call, with 28 threads.
- nx-cugraph ran with and without a memory pool, except on LiveJournal (pool only). The faster counts.
- Self-loops are removed, for both sides. Less than 10% apart counts as level.
- Louvain, PageRank and HITS run with each library's default settings. Katz is not counted: each
  side picks its own alpha. Eigenvector on cit-Patents is left out: that graph has no cycles, so
  it has no such scores.
- Not in BloodGraph: personalized PageRank, k-truss, sampled edge betweenness, ego graphs.

## Are the answers right?

- Component counts, core numbers and triangle counts are identical across all engines that finished.
- PageRank agrees with a high-precision reference to 1e-7.
- Every command is compared with NetworkX, igraph or SciPy on hundreds of random graphs. See
  [Correctness](../correctness.md).

## Run it yourself

```console
$ python3 bench/scale_bench.py kernel --out results.jsonl net.bgraph
$ python3 bench/scale_report.py
$ python3 bench/crosscheck.py
```

The nx-cugraph test is in `bench/nx_cugraph_*`. All
[raw data](https://github.com/hridaydutta123/bloodgraph/tree/master/bench/results) and
[the full report](https://github.com/hridaydutta123/bloodgraph/blob/master/bench/SCALE_RESULTS.md) are
public. Older results are in
[RESULTS.md](https://github.com/hridaydutta123/bloodgraph/blob/master/bench/RESULTS.md) and
[FULL_RESULTS.md](https://github.com/hridaydutta123/bloodgraph/blob/master/bench/FULL_RESULTS.md).
