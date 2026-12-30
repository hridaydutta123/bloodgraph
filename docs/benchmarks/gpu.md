---
description: "BloodGraph on a CPU against NVIDIA's cuGraph and nx-cugraph on an RTX 4060."
---

# Compared with GPUs

**No GPU? You can match one, and often beat it.** BloodGraph uses only the CPU. We compared it with
NVIDIA's two GPU libraries in three tests:

| Test | Compared with | BloodGraph faster | Level | GPU faster |
|---|---|---|---|---|
| [Whole Python calls](#whole-python-calls), NVIDIA's networks | nx-cugraph | **<!-- bench:won calls 0 -->** | <!-- bench:won calls 1 --> | <!-- bench:won calls 2 --> |
| [Calculation only](#calculation-only), NVIDIA's networks | cuGraph | **<!-- bench:won calc 0 -->** | <!-- bench:won calc 1 --> | <!-- bench:won calc 2 --> |
| [Calculation only](#our-networks), our networks | cuGraph | **50** | – | 10 |

**What decides it:**

- **The analysis.** BloodGraph leads at communities, k-cores and connected components. The GPU leads at
  PageRank and most betweenness runs.
- **The size.** BloodGraph wins all but one test on the small network. On the two largest, the GPU wins more
  of the pure calculations.
- **What you wait for.** In a whole Python call the answer also has to reach Python. That takes the GPU
  longer, so BloodGraph wins more often there.

The GPU is an RTX 4060 with 8 GB, an entry-level card. Expect a larger GPU to do better, above all on
the big networks.

## NVIDIA's networks

NVIDIA publishes a [benchmark](https://docs.nvidia.com/cugraph/latest/nx_cugraph/benchmarks/) of
nx-cugraph, which runs NetworkX code on the GPU. We ran its analyses on its four networks, with the same
files for both sides. NVIDIA took no part. In both tests, each side has the network in memory already.

### Whole Python calls

From the call until its result is a Python object, as NVIDIA measures it.

<!-- bench:nxgrid calls -->

NVIDIA calls k-truss with k = 2, which keeps every edge: the GPU returns at once, while BloodGraph writes a
new network. The next test has k = 5, where there is work to do.

NVIDIA [ended nx-cugraph](https://docs.nvidia.com/datascience/notices/rsn0066/) with release 26.12, while
cuGraph continues.

### Calculation only

The time to calculate, without handing over the result. This is the GPU's best case: cuGraph is called
directly and its result stays on the GPU. PageRank, HITS and eigenvector scores must be accurate to
0.000001, and cuGraph's fastest setting that manages it counts.

<!-- bench:nxgrid calc -->

Two results are missing because neither side has a clear answer: eigenvector scores on amazon0302 and on
cit-Patents, which has no cycles.

### Check the accuracy

nx-cugraph follows NetworkX's stopping rule for PageRank, which gets looser as the network grows. With
default settings, as in NVIDIA's benchmark, it stops early on large networks:

| | Time | Total error | True top 100 found |
|---|---|---|---|
| cit-Patents, BloodGraph | 0.50 s | 0.000000002 | **100** |
| cit-Patents, nx-cugraph, default | 0.41 s | 0.19 | 21 |
| cit-Patents, nx-cugraph, tight tolerance | **0.43 s** | 0.00000007 | 100 |
| LiveJournal, BloodGraph | 1.13 s | 0.000000004 | **100** |
| LiveJournal, nx-cugraph, default | 0.72 s | 0.33 | 52 |
| LiveJournal, nx-cugraph, tight tolerance | **0.96 s** | 0.0000001 | 100 |

This is a setting, not a bug: pass a smaller `tol`. The GPU stays faster.

### All times

??? note "Whole Python calls: 21 functions"

    NVIDIA's own figures come from another machine (Xeon w9-3495X, RTX 3090) and nx-cugraph 25.02.

    <!-- bench:nxtables -->

??? note "Calculation only: 11 analyses"

    <!-- bench:calctable -->

## Our networks

Six analyses on ten undirected networks with 0.9 to 35 million edges, calculation only.

How many times faster BloodGraph is than cuGraph once both have the network in memory. Below 1× the
GPU is faster.

<!-- bench:grid gpu -->

Two of the 60 tests are within 5%; treat them as ties. Orkut does not fit in 8 GB, and
that is not counted as a win. With BloodGraph limited to one CPU thread, cuGraph is faster in 50 of 60.

### Exact times

<!-- bench:versus -->

### From a text file to an answer

A complete run on LiveJournal: start, read the 500 MB edge list, analyze it and exit. Shorter is
better. Memory is system RAM; cuGraph uses GPU memory on top of it. cuGraph uses a memory pool here too.

<!-- bench:jobs livejournal gpu -->

Rules for all tests: [How we test](method.md).
