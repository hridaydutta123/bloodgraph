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
TOTAL          3376                      keep under --memory-limit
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

- Louvain and label propagation are deterministic with one thread; with more,
  partitions vary slightly between runs. Parallel PageRank agrees to
  about 1e-7 in total. The other results do not depend on K beyond floating-point
  rounding.
- `betweenness` and `closeness` keep working arrays per thread, so memory
  grows with K.
- `--profile` prints load and compute time to stderr:

```console
$ bloodgraph pagerank net.bgraph --threads 8 --profile --top 3
```

## Budget discipline

- Prefer `--approximate` diameter and sampled betweenness at scale; go
  `--exact` only when the answer will be published.
- `filter --min-degree K` before running quadratic algorithms; the
  subgraph usually carries the structure you care about.
- `sample --vertices N` gives a uniform vertex-induced sample for quick
  looks.
- [How we test](../benchmarks/method.md) documents the exact machine and
  flags behind every number, so you can reproduce them.
