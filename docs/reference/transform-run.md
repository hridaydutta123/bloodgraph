---
description: "Filter, sample, plan and batch your analyses."
---

# Transform & run

## `filter`

```
filter <g.bgraph> --min-degree K -o <out.bgraph>
```

Vertex-induced subgraph on vertices of degree ≥ K. The standard
pre-processing step before quadratic algorithms. Names/weights carry
through.

```console
$ bloodgraph filter k.bgraph --min-degree 5 -o kf.bgraph
filtered: n=10 m=44 -> kf.bgraph
```

## `sample`

```
sample <g.bgraph> --vertices N -o <out.bgraph> [--seed N]
```

Uniform vertex-induced sample. Same-seed determinism as the generators.

```console
$ bloodgraph sample k.bgraph --vertices 12 -o ks.bgraph
sampled: n=12 m=20 -> ks.bgraph
```

## `analyze`

```
analyze <g.bgraph> --algorithms A1,A2,...
```

Runs several algorithms over **one graph load**, the CLI form of `run`
for ad-hoc batches. Output is one summary line per algorithm plus the
total time.

```console
$ bloodgraph analyze k.bgraph --algorithms degree,pagerank,kcore,components,triangles,clustering
analyze degree: mean=4.588235294117647
analyze pagerank: max=0.1009191800291753
analyze kcore: max_core=4
analyze components: count=1 largest=34
analyze triangles: 45
analyze clustering: 0.2556818181818182
analyze total: 0 ms (graph loaded once)
```

## `run`

```
run <pipeline.toml>
```

Declarative batch: the graph loads once, each algorithm runs in sequence
with shared output settings.

```toml
graph = "net.bgraph"
format = "table"          # table|csv|tsv|json|jsonl
top = 5
threads = 1
algorithms = ["pagerank", "kcore", "components"]
```

Every entry of `algorithms` is dispatched exactly as if you had typed the
command: same flags, same formats, same exit-code semantics. One failing
algorithm fails the pipeline (exit 1) after reporting what succeeded.

## `benchmark`

```
benchmark <g.bgraph>
```

Timing report on a fixed internal workload (a generated BA graph sized
from your input): generation, pagerank, components, k-core. A smoke test
for machine performance, not a microbenchmark of your graph.

```console
$ bloodgraph benchmark k.bgraph
benchmark graph: n=20000 m=399890 components=1
workload            ms
------------------  --
generate_ba_20k_10  39
pagerank            0
...
```

## `plan`

```
plan <g.bgraph> --algorithm A
```

Resource estimate for an algorithm on your graph: extra bytes, big-O
complexity, and the resident-graph cost.

```console
$ bloodgraph plan k.bgraph --algorithm pagerank
algorithm      extra_bytes  complexity   note
-------------  -----------  -----------  ------------------------------------
pagerank       544          O(iter * m)  loads once, reused across algorithms
...
TOTAL          3376                      keep under --memory-limit
```

## `report`

```
report <g.bgraph> [-o out.md] [--html] [--top N]
```

One-shot profile card over a single graph load — the numbers a first
look needs, in one invocation:

- **Overview**: vertices, edges, density, degree summary, isolated count
- **Structure**: components, max k-core, triangles, clustering,
  assortativity, approximate diameter
- **Communities** (Louvain, undirected graphs): count, modularity Q, the
  five largest communities
- **Key vertices**: top pagerank and top degree (count with `--top N`)

Default output is markdown on stdout. `--html` writes a self-contained
page (no external assets) that also embeds an inline network drawing for
graphs up to 2000 vertices; `-o FILE` picks the destination, otherwise
stdout.

```console
$ bloodgraph report k.bgraph
# Graph profile

_34 vertices · 78 edges · computed in 0 ms_

## Overview
| metric | value |
|---|---:|
| vertices | 34 |
| edges | 78 |
...

$ bloodgraph report net.bgraph --html -o report.html
wrote report (100000 vertices, 612 ms) -> report.html
```

Directed graphs skip the triangle/clustering and community sections
instead of failing, so `report` works on everything the CLI can load.
