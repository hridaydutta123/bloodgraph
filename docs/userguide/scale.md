---
description: "Millions of vertices on one machine, within a memory budget."
---

# Working at scale

BloodGraph is built for million-vertex graphs from a 100 MiB budget. This
chapter is about how to keep it that way.

## The numbers

Compute time at 1M vertices / 10M arcs on one core of an i7-14700 (see
[Benchmarks](../benchmarks/cpu.md) for the full table):

| Workload | Time |
|---|---|
| import (streaming) | seconds, ~1 MiB buffer |
| pagerank | 0.22 s (0.03 s with 28 threads) |
| k-core | 0.10 s |
| components | 0.02 s |
| peak RAM (generate BA) | ~104 MiB |

## Know before you run: `plan`

`plan` estimates memory and complexity for an algorithm on *your* graph:

```console
$ bloodgraph plan net.bgraph --algorithm pagerank
```

```
algorithm      extra_bytes  complexity   note
-------------  -----------  -----------  ------------------------------------
pagerank       544          O(iter * m)  loads once, reused across algorithms
...
TOTAL          3376                      memory to have free
```

## Batch analysis: `run`

`run` loads the graph **once** and executes a list of algorithms from a
small TOML file, the tool to use when you want five metrics and don't
want five loads:

```toml
# pipeline.toml
graph = "net.bgraph"
format = "table"
top = 5
algorithms = ["pagerank", "kcore", "components"]
```

```console
$ bloodgraph run pipeline.toml
```

## Streaming ingestion

`import` never holds the whole file: a ~1 MiB buffer streams edge lines
into the store. Multi-GB edge lists import in constant memory. Integer-ID
files (0..n-1, dense) take a fast path that skips the ID table entirely;
names cost a hash table.

## Threads

`--threads K` runs `import`, `pagerank`, `components`, `kcore`, `triangles`,
`clustering`, `betweenness`, `closeness`, `harmonic` and `communities` on K
workers. The default is 1.

- `betweenness` and `closeness` keep working arrays per thread, so memory
  grows with K.
- `--profile` prints load and compute time to stderr:

```console
$ bloodgraph pagerank net.bgraph --threads 8 --profile --top 3
```

## The same answer every time

Most commands print the same output on every run, whatever `--threads` is. With several
threads, four do not:

| Analysis | What can change between runs |
|---|---|
| `pagerank` | the last digits; all scores together move by less than 1e-7 |
| `betweenness` | the 15th digit, and only with a different `--threads` |
| `communities` (Louvain) | some vertices change group; the quality (modularity) stays within about 0.004 |
| `communities --algorithm label-prop` | more vertices change group; the quality varies by about 0.01, more on small networks |

Add `--deterministic` for identical output, on every run and with any number of threads:

```console
$ bloodgraph communities net.bgraph --threads 8 --deterministic
```

In Python: `g.pagerank(threads=8, deterministic=True)`, and the same for `betweenness` and
`communities`. The price, as calculation time on an i7-14700 with 28 threads:

| Network | Analysis | Normal | `--deterministic` |
|---|---|---|---|
| cit-Patents, directed | PageRank | 0.14 s | 0.19 s |
| cit-Patents, undirected | PageRank | 0.19 s | 0.85 s |
| soc-LiveJournal1, directed | PageRank | 0.69 s | 2.00 s |
| soc-LiveJournal1, undirected | PageRank | 0.41 s | 2.13 s |
| soc-LiveJournal1, undirected | Louvain | 3.80 s | 3.21 s |
| soc-LiveJournal1, undirected | label propagation | 1.80 s | 1.05 s |
| soc-LiveJournal1, undirected | betweenness, 10 sources | 1.37 s | 1.37 s |

On smaller networks and with fewer threads, the community methods also get slower: up to
6 times on a network that takes a hundredth of a second, about 1.3 times for Louvain with 8 threads.

The promise is for one version of bloodgraph: a new version may improve a method and change its output.

## When memory or disk runs out

Reading a `.bgraph` file takes twice its size for a moment. BloodGraph asks for the memory first and stops with
a message when there is too little:

```
bloodgraph: orkut.bgraph needs at least 1.9 GB of memory, and 1.2 GB is free
```

For scale: Orkut, with 117 million edges, imports in 4 s and 3.5 GB on the test PC. PageRank, k-core, triangles
and connected components on it stay at 1.9 GB, communities at 3.2 GB.

The check is made for loading, importing, generating, communities, k-truss and the commands that need the
reversed network. It asks only for what is certain to be used, so a network that fits by a hair can still run out.
Linux then ends the program itself (exit status 137), or it stops with `arena_out_of_memory` (exit status 101).
The check works on Linux, with the limits of a container included.

A file appears under its name only when it is complete. A full disk, Ctrl-C or a request to stop leaves the old
file as it was, and nothing half-written beside it.

## Budget discipline

- Prefer `--approximate` diameter and sampled betweenness at scale; go
  `--exact` only when the answer will be published.
- `filter --min-degree K` before commands that visit every pair of
  vertices (closeness, exact diameter, efficiency); the
  subgraph usually carries the structure you care about.
- `sample --vertices N` gives a uniform vertex-induced sample for quick
  looks.
- [How we test](../benchmarks/method.md) documents the exact machine and
  flags behind every number, so you can reproduce them.
