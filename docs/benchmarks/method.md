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

The tests on NVIDIA's networks use its four: netscience, amazon0302, cit-Patents and
soc-LiveJournal1. The last is the directed LiveJournal network with 68 million links. It is not the
com-LiveJournal above, which has 35 million undirected ones.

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
  is.
- cuGraph times leave out copying the graph to the GPU.

## Rules: NVIDIA's networks

Both tests use the same four files for both sides: netscience, amazon0302, cit-Patents and
soc-LiveJournal1, without self-loops. Each side has the network in memory. BloodGraph ran with 28
threads. One warm-up, then the median of the next three runs (fewer for GPU runs that take many
seconds). Less than 10% apart counts as level.

**Whole Python calls**

- As NVIDIA does: from the Python call until its Python result exists, with nx-cugraph 26.12.
- nx-cugraph ran with and without a 6 GB memory pool. The faster counts.
- Louvain, PageRank and HITS run with each library's default settings. Katz is not counted: each
  side picks its own alpha.
- Not counted either: HITS on amazon0302, where nx-cugraph stops without a result at default settings, and
  eigenvector on cit-Patents, which has no cycles and so no clear answer.
- Not in BloodGraph: sampled edge betweenness, ego graphs.

**Calculation only**

- cuGraph 26.12 with a 6 GB memory pool, called directly. Its result stays on the GPU. BloodGraph
  reports its own calculation time.
- PageRank, HITS and eigenvector must solve their defining equation to 0.000001 of the total score. We
  checked both sides with the same independent code. cuGraph ran in single and double precision with up
  to ten tolerances, and its fastest accurate run counts. BloodGraph has one setting, which is stricter.
- Betweenness starts from the same vertices on both sides.
- With 100 starting vertices, cuGraph ran out of memory on LiveJournal. That is not counted as a win.

## Rules changed over time

- 30 December 2026: BloodGraph 0.40.0 keeps the network loaded between Python calls. Before, it read its
  file on every call and won 14 of 69 whole Python calls.
- 30 December 2026: every BloodGraph and cuGraph result was measured again, with 0.43.0 and cuGraph 26.12. The
  exceptions are Orkut, which cuGraph cannot hold, and the last two columns of the PageRank accuracy table
  (cuGraph 26.10). Personalized PageRank and k-truss are new. The CPU
  libraries' times are from the day before.

## Are the answers right?

- Component counts, core numbers and triangle counts are identical across all engines that finished.
- On NVIDIA's networks, component counts, distances, triangles and core numbers are identical to
  cuGraph's.
- Betweenness agrees with cuGraph's too, with one exception: cit-Patents with 100 starting vertices, where
  161 of 23,887 scores differ. An independent calculation agrees with BloodGraph on all of them, and so
  does cuGraph when it runs one starting vertex at a time.
- PageRank agrees with a high-precision reference to 1e-7.
- Every command is compared with NetworkX, igraph or SciPy on hundreds of random graphs. See
  [Correctness](../correctness.md).

## Run it yourself

```console
$ python3 bench/scale_bench.py kernel --out results.jsonl net.bgraph
$ python3 bench/scale_report.py
$ python3 bench/crosscheck.py
```

The tests on NVIDIA's networks are `bench/gpu_calc.py` and `bench/nx_cugraph_*`. All
[raw data](https://github.com/hridaydutta123/bloodgraph/tree/master/bench/results) and
[the full report](https://github.com/hridaydutta123/bloodgraph/blob/master/bench/SCALE_RESULTS.md) are
public. Older results are in
[RESULTS.md](https://github.com/hridaydutta123/bloodgraph/blob/master/bench/RESULTS.md) and
[FULL_RESULTS.md](https://github.com/hridaydutta123/bloodgraph/blob/master/bench/FULL_RESULTS.md).
