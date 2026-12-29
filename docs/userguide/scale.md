# Working at scale

BloodGraph is built for million-vertex graphs from a 100 MiB budget. This
chapter is about how to keep it that way.

## The numbers

Measured at 1M vertices / 10M arcs on a single core (see
[Benchmarks](../benchmarks.md) for the full table):

| Workload | Time |
|---|---|
| import (streaming) | seconds, ~1 MiB buffer |
| pagerank | 0.73 s |
| k-core | 0.44 s |
| components | 0.18 s |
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
small TOML file — the tool to use when you want five metrics and don't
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
files (0..n-1, dense) take a fast path that skips the ID table entirely —
names cost a hash table.

## Threads

`--threads K` switches supported hot paths (e.g. `pagerank`) to parallel
implementations. Check `benchmark` for what parallelism buys on your
machine:

```console
$ bloodgraph benchmark net.bgraph
```

## Budget discipline

- Prefer `--approximate` diameter and sampled betweenness at scale; go
  `--exact` only when the answer will be published.
- `filter --min-degree K` before running quadratic algorithms — the
  subgraph usually carries the structure you care about.
- `sample --vertices N` gives a uniform vertex-induced sample for quick
  looks.
- The [benchmarks](../benchmarks.md) page documents the exact machine and
  flags behind every number, so you can reproduce them.
