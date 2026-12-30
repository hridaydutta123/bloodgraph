---
description: "BloodGraph on NVIDIA's own nx-cugraph benchmark: same graphs, same calls, wins and losses."
---

# NVIDIA's nx-cugraph benchmark

NVIDIA publishes a [benchmark](https://docs.nvidia.com/cugraph/latest/nx_cugraph/benchmarks/) of
nx-cugraph, its GPU backend for NetworkX. We ran the same algorithms on the same four graphs, on
one desktop: BloodGraph on the CPU (Intel i7-14700, 28 threads) and nx-cugraph 26.10 on the GPU
(GeForce RTX 4060, 8 GB). NVIDIA [ended nx-cugraph](https://docs.nvidia.com/datascience/notices/rsn0066/)
with release 26.12; cuGraph itself continues.

**14 wins for BloodGraph, 11 level, 44 wins for the GPU.** The GPU is faster at most
single calls once the graph is in its memory. BloodGraph is ahead or level here:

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

## PageRank: check the accuracy

nx-cugraph follows NetworkX's stopping rule, which gets looser as the graph grows. With default
settings, as in NVIDIA's benchmark, it stops early on these graphs:

| | Time | Total error | True top 100 found |
|---|---|---|---|
| cit-Patents, BloodGraph | 0.74 s | 0.000000002 | **100** |
| cit-Patents, nx-cugraph, default | 0.42 s | 0.19 | 21 |
| cit-Patents, nx-cugraph, tight tolerance | **0.44 s** | 0.00000007 | 100 |
| LiveJournal, BloodGraph | 1.63 s | 0.00000003 | **100** |
| LiveJournal, nx-cugraph, default | 0.74 s | 0.33 | 52 |
| LiveJournal, nx-cugraph, tight tolerance | **0.98 s** | 0.0000001 | 100 |

This is a setting, not a bug: pass a smaller `tol`. The GPU stays faster.

## How it was measured

- As NVIDIA does: one warm-up, then the time from the Python call until its Python result exists.
  We take the median of the next three runs (two for calls over about 7 seconds).
- The GPU has the graph in memory already. BloodGraph starts and reads its file on every call.
- nx-cugraph ran with and without a memory pool, except on LiveJournal (pool only). The faster counts.
- Self-loops are removed, for both sides. Less than 10% apart counts as level.
- Louvain, PageRank and HITS run with each library's default settings. Katz is not counted: each
  side picks its own alpha. Eigenvector on cit-Patents is left out: that graph has no cycles, so
  it has no such scores.
- NVIDIA's own figures are from another machine (Xeon w9-3495X, RTX 3090) and nx-cugraph 25.02.
- Not in BloodGraph: personalized PageRank, k-truss, sampled edge betweenness, ego graphs.
- Scripts: `bench/nx_cugraph_*`. Data: `bench/results/nx_cugraph.jsonl`.

## soc-LiveJournal1

BloodGraph 6, level 2, GPU 9.

| Algorithm | BloodGraph, CPU | nx-cugraph, RTX 4060 | Faster | NVIDIA's page, RTX 3090 | NetworkX, NVIDIA's page |
|---|---|---|---|---|---|
| pagerank | 1.57 s | 0.66 s | GPU 2.4× | 1.19 s | 224 s |
| hits | 5.73 s | 1.48 s | GPU 3.9× | 2.69 s | 234 s |
| eigenvector_centrality | 2.75 s | 0.69 s | GPU 4.0× | 1.22 s | 458 s |
| katz_centrality | 1.04 s | did not converge | – | 3.08 s | 76,304 s |
| out_degree_centrality | 1.29 s | 0.38 s | GPU 3.4× | 0.99 s | 1.71 s |
| betweenness_centrality, k=10 | 3.54 s | 1.64 s | GPU 2.2× | 2.30 s | 610 s |
| betweenness_centrality, k=100 | 28.58 s | out of memory | – | 13.72 s | 6,689 s |
| is_weakly_connected | 0.29 s | 0.65 s | **BloodGraph 2.2×** | 0.36 s | 22.80 s |
| number_weakly_connected_components | 0.29 s | 0.65 s | **BloodGraph 2.3×** | 0.37 s | 23.51 s |
| weakly_connected_components | 0.76 s | 0.87 s | **BloodGraph 1.2×** | 1.17 s | 24.03 s |
| overall_reciprocity | 0.50 s | 0.16 s | GPU 3.0× | 0.11 s | 240 s |
| single_source_shortest_path_length | 0.81 s | 0.60 s | GPU 1.4× | 1.08 s | 15.35 s |
| descendants | 0.94 s | 0.47 s | GPU 2.0× | 0.75 s | 61.84 s |
| triangles | 1.28 s | 1.30 s | level | 1.77 s | 221 s |
| clustering | 1.42 s | 1.39 s | level | 1.90 s | 2,149 s |
| average_clustering | 1.52 s | 0.97 s | GPU 1.6× | 0.76 s | 2,151 s |
| transitivity | 0.76 s | 0.97 s | **BloodGraph 1.3×** | 0.76 s | 2,157 s |
| core_number | 0.72 s | 1.59 s | **BloodGraph 2.2×** | – | – |
| louvain_communities | 4.81 s | 30.05 s | **BloodGraph 6.2×** | 20.55 s | 4,292 s |

## cit-Patents

BloodGraph 1, level 3, GPU 13.

| Algorithm | BloodGraph, CPU | nx-cugraph, RTX 4060 | Faster | NVIDIA's page, RTX 3090 | NetworkX, NVIDIA's page |
|---|---|---|---|---|---|
| pagerank | 0.73 s | 0.36 s | GPU 2.0× | 0.88 s | 72.13 s |
| hits | 3.29 s | 0.78 s | GPU 4.2× | 1.89 s | 64.04 s |
| katz_centrality | 0.67 s | 0.39 s | – | 0.91 s | 275 s |
| out_degree_centrality | 1.07 s | 0.32 s | GPU 3.4× | 0.78 s | 1.20 s |
| betweenness_centrality, k=10 | 0.62 s | 0.38 s | GPU 1.6× | 0.96 s | 95.75 s |
| betweenness_centrality, k=100 | 0.85 s | 0.42 s | GPU 2.0× | 1.86 s | 967 s |
| is_weakly_connected | 0.23 s | 0.21 s | level | 0.20 s | 10.31 s |
| number_weakly_connected_components | 0.22 s | 0.21 s | level | 0.20 s | 10.79 s |
| weakly_connected_components | 0.61 s | 0.45 s | GPU 1.4× | 0.95 s | 10.93 s |
| overall_reciprocity | 0.23 s | 37.1 ms | GPU 6.3× | 51.5 ms | 78.58 s |
| single_source_shortest_path_length | 0.15 s | 41.8 ms | GPU 3.7× | 31.9 ms | 90 µs |
| descendants | 0.16 s | 41.7 ms | GPU 3.7× | 31.5 ms | 128 µs |
| triangles | 0.70 s | 0.51 s | GPU 1.4× | 0.99 s | 55.30 s |
| clustering | 0.81 s | 0.58 s | GPU 1.4× | 1.08 s | 182 s |
| average_clustering | 0.86 s | 0.23 s | GPU 3.7× | 0.21 s | 182 s |
| transitivity | 0.38 s | 0.23 s | GPU 1.6× | 0.21 s | 197 s |
| core_number | 0.54 s | 0.58 s | level | – | – |
| louvain_communities | 2.98 s | 7.54 s | **BloodGraph 2.5×** | 8.84 s | 2,409 s |

## amazon0302

BloodGraph 0, level 4, GPU 13.

| Algorithm | BloodGraph, CPU | nx-cugraph, RTX 4060 | Faster | NVIDIA's page, RTX 3090 | NetworkX, NVIDIA's page |
|---|---|---|---|---|---|
| pagerank | 40.7 ms | 26.3 ms | GPU 1.5× | 37.1 ms | 2.83 s |
| hits | 0.92 s | did not converge | – | – | – |
| eigenvector_centrality | 2.09 s | 36.0 ms | GPU 57.9× | – | – |
| katz_centrality | 81.9 ms | 26.8 ms | – | 38.4 ms | 24.87 s |
| out_degree_centrality | 56.0 ms | 21.1 ms | GPU 2.7× | 27.2 ms | 58.7 ms |
| betweenness_centrality, k=10 | 76.5 ms | 60.8 ms | GPU 1.3× | 0.25 s | 14.26 s |
| betweenness_centrality, k=100 | 0.49 s | 0.25 s | GPU 2.0× | 2.20 s | 111 s |
| is_weakly_connected | 16.9 ms | 16.2 ms | level | 49.7 ms | 0.47 s |
| number_weakly_connected_components | 17.8 ms | 16.4 ms | level | 49.6 ms | 0.49 s |
| weakly_connected_components | 43.4 ms | 21.8 ms | GPU 2.0× | 64.2 ms | 0.49 s |
| overall_reciprocity | 23.2 ms | 1.5 ms | GPU 15.2× | 8.0 ms | 4.53 s |
| single_source_shortest_path_length | 38.5 ms | 22.0 ms | GPU 1.7× | 44.6 ms | 0.28 s |
| descendants | 40.0 ms | 15.5 ms | GPU 2.6× | 32.7 ms | 1.26 s |
| triangles | 37.7 ms | 22.3 ms | GPU 1.7× | 46.0 ms | 2.59 s |
| clustering | 42.2 ms | 26.3 ms | GPU 1.6× | 49.7 ms | 6.78 s |
| average_clustering | 43.2 ms | 12.9 ms | GPU 3.4× | 23.0 ms | 6.75 s |
| transitivity | 24.0 ms | 12.8 ms | GPU 1.9× | 22.7 ms | 7.53 s |
| core_number | 30.1 ms | 32.9 ms | level | 67.7 ms | 1.52 s |
| louvain_communities | 0.11 s | 0.11 s | level | 0.42 s | 43.66 s |

## netscience

BloodGraph 7, level 2, GPU 9.

| Algorithm | BloodGraph, CPU | nx-cugraph, RTX 4060 | Faster | NVIDIA's page, RTX 3090 | NetworkX, NVIDIA's page |
|---|---|---|---|---|---|
| pagerank | 8.7 ms | 2.7 ms | GPU 3.2× | 3.9 ms | 6.6 ms |
| hits | 13.2 ms | 2.9 ms | GPU 4.5× | 4.3 ms | 7.3 ms |
| eigenvector_centrality | 11.2 ms | 2.7 ms | GPU 4.1× | 3.9 ms | 28.6 ms |
| katz_centrality | 7.4 ms | did not converge | – | 34.5 ms | 4.22 s |
| out_degree_centrality | 2.0 ms | 230 µs | GPU 8.9× | 634 µs | 287 µs |
| betweenness_centrality, k=10 | 3.6 ms | 5.8 ms | **BloodGraph 1.6×** | 19.9 ms | 5.4 ms |
| betweenness_centrality, k=100 | 3.9 ms | 6.5 ms | **BloodGraph 1.7×** | 0.18 s | 42.5 ms |
| is_weakly_connected | 4.3 ms | 11.1 ms | **BloodGraph 2.6×** | 31.5 ms | 29 µs |
| number_weakly_connected_components | 4.2 ms | 11.2 ms | **BloodGraph 2.7×** | 31.7 ms | 1.3 ms |
| weakly_connected_components | 4.7 ms | 13.7 ms | **BloodGraph 2.9×** | 36.6 ms | 1.3 ms |
| overall_reciprocity | 5.1 ms | 650 µs | GPU 7.9× | 1.9 ms | 15.4 ms |
| single_source_shortest_path_length | 3.4 ms | 3.4 ms | level | 5.6 ms | 236 µs |
| descendants | 3.5 ms | 3.3 ms | level | 5.6 ms | 326 µs |
| triangles | 4.5 ms | 3.3 ms | GPU 1.4× | 8.1 ms | 5.1 ms |
| clustering | 4.6 ms | 3.7 ms | GPU 1.2× | 9.2 ms | 14.6 ms |
| average_clustering | 4.8 ms | 3.7 ms | GPU 1.3× | 9.2 ms | 14.9 ms |
| transitivity | 4.4 ms | 3.7 ms | GPU 1.2× | 9.1 ms | 15.3 ms |
| core_number | 4.0 ms | 5.7 ms | **BloodGraph 1.4×** | 10.7 ms | 2.4 ms |
| louvain_communities | 5.6 ms | 15.2 ms | **BloodGraph 2.7×** | 29.2 ms | 72.4 ms |
