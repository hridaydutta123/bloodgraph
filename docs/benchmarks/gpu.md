---
description: "BloodGraph on a CPU against NVIDIA's cuGraph and nx-cugraph on an RTX 4060."
---

# Compared with GPUs

**No GPU? You can still get close, and sometimes win.** BloodGraph uses only the CPU. NVIDIA has
two ways to analyze networks on a GPU, and we tested both:

| | What it is | Tests | BloodGraph faster | Level | GPU faster |
|---|---|---|---|---|---|
| [**cuGraph**](#cugraph) | NVIDIA's GPU graph library | Our six analyses, 10 networks | **48** | – | 12 |
| [**nx-cugraph**](#nx-cugraph) | Runs NetworkX code on cuGraph | NVIDIA's published benchmark, 4 networks | 14 | 11 | **44** |

**Why the two results differ.** They measure different things:

- **What is timed.** The cuGraph test times only the computation. The nx-cugraph test times a whole
  Python call. There, the GPU has the network in memory already, while BloodGraph starts and reads its
  file on every call.
- **Which analyses.** Ours has six. NVIDIA's has 19, and the GPU leads most in several that ours leaves
  out, such as HITS, eigenvector and reciprocity.
- **Which networks.** Ours are undirected with 0.9 to 35 million edges. NVIDIA's are mostly directed and
  start at 5,000 edges.

The GPU is an RTX 4060 with 8 GB, an entry-level card. Expect a larger GPU to do better, above all on
the big networks.

## cuGraph

How many times faster BloodGraph is than cuGraph once both have the network in memory. Below 1× the
GPU is faster.

<!-- bench:grid gpu -->

Four of the 60 tests are within 5%, two each way; treat them as ties. Orkut does not fit in 8 GB, and
that is not counted as a win. With BloodGraph limited to one CPU thread, cuGraph is faster in 50 of 60.

### Exact times

<!-- bench:versus -->

### From a text file to an answer

A complete run on LiveJournal: start, read the 500 MB edge list, analyze it and exit. Shorter is
better. Memory is system RAM; cuGraph uses GPU memory on top of it. These cuGraph runs did not use a
memory pool, which can make it faster.

<!-- bench:jobs livejournal gpu -->

## nx-cugraph

nx-cugraph lets NetworkX code run on the GPU. NVIDIA publishes a
[benchmark](https://docs.nvidia.com/cugraph/latest/nx_cugraph/benchmarks/) of it. We ran the same
algorithms on the same four networks; NVIDIA took no part. NVIDIA
[ended nx-cugraph](https://docs.nvidia.com/datascience/notices/rsn0066/) with release 26.12, while
cuGraph continues.

<!-- bench:nxgrid -->

The GPU is faster at most single calls. BloodGraph is ahead at finding communities and k-cores in
the large networks, and at connected components in LiveJournal.

### Where BloodGraph does best

| | BloodGraph, CPU | nx-cugraph, RTX 4060 |
|---|---|---|
| Louvain communities, LiveJournal | **4.8 s**, modularity **0.764** | 30.0 s, modularity 0.743 |
| Louvain communities, cit-Patents | **3.0 s**, modularity **0.833** | 7.5 s, modularity 0.812 |
| k-core, LiveJournal | **0.72 s** | 1.59 s |
| Connected components, LiveJournal | **0.29 s** | 0.65 s |
| Text file to PageRank, amazon0302 | **0.15 s** | 2.1 s |
| Text file to PageRank, cit-Patents | **2.5 s** | 3.2 s |
| Text file to PageRank, LiveJournal | 3.4 s | 3.4 s |
| Betweenness, k=100, LiveJournal | **28.6 s** | out of memory (8 GB) |

The text-file runs are separate from the 69 tests above. Here LiveJournal is the directed
soc-LiveJournal1 network with 68 million edges, not the undirected one used for cuGraph.

### PageRank: check the accuracy

nx-cugraph follows NetworkX's stopping rule, which gets looser as the network grows. With default
settings, as in NVIDIA's benchmark, it stops early on these networks:

| | Time | Total error | True top 100 found |
|---|---|---|---|
| cit-Patents, BloodGraph | 0.74 s | 0.000000002 | **100** |
| cit-Patents, nx-cugraph, default | 0.42 s | 0.19 | 21 |
| cit-Patents, nx-cugraph, tight tolerance | **0.44 s** | 0.00000007 | 100 |
| LiveJournal, BloodGraph | 1.63 s | 0.00000003 | **100** |
| LiveJournal, nx-cugraph, default | 0.74 s | 0.33 | 52 |
| LiveJournal, nx-cugraph, tight tolerance | **0.98 s** | 0.0000001 | 100 |

This is a setting, not a bug: pass a smaller `tol`. The GPU stays faster.

### All 19 functions

NVIDIA's own figures come from another machine (Xeon w9-3495X, RTX 3090) and nx-cugraph 25.02.

<!-- bench:nxtables -->

Rules for both tests: [How we test](method.md).
