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

Runs several algorithms over **one graph load** — the CLI form of `run`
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
command — same flags, same formats, same exit-code semantics. One failing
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
