---
description: "Every command compared with NetworkX, igraph and SciPy, on every push."
hide:
  - navigation
---

# Correctness

Every command that computes something is compared with an independent
implementation, on every push.

## 1. The audit: every command, hundreds of graphs

`bench/verify.py` runs each command on random graphs and compares the whole
answer, vertex by vertex, with NetworkX, igraph, SciPy, or the definition
written out directly. Where two references exist, they must first agree with
each other.

```console
$ python3 bench/verify.py --graphs 40
7129 comparisons, 0 mismatches in 0 of 79 checks
```

It covers directed, undirected and weighted graphs, disconnected pieces,
self-loops, repeated edges, all file formats in both directions, the
generators, and larger graphs at 1, 3 and 8 threads. Use `--seed` for graphs
nobody has tried yet.

On real networks, k-core, components, triangles, clustering, degrees and
PageRank match igraph at every vertex: Amazon, DBLP, YouTube, California roads
and the Google web graph, up to 4.3 million edges.

`bench/pagerank_stress.py` checks PageRank while other programs compete for the
CPU, the hardest case for parallel sweeps. The error stays below 1e-7.

!!! note "What the first audit found"
    The audit was written for version 0.37.0 and found wrong results in earlier
    versions. All are fixed, and the
    [changelog](https://github.com/hridaydutta123/bloodgraph/blob/master/CHANGELOG.md)
    lists each one. If you used the commands listed there in an older version,
    run them again.

## 2. Unit tests

**115 unit tests** on small graphs with known answers:

```console
$ blood test
ok listed=0 picked=115 executed=115 passed=115 failed=0
```

## 3. NetworkX crosscheck: independent implementation

`bench/crosscheck.py` builds a deterministic 2,000-node graph, then
compares BloodGraph against NetworkX across 9 algorithm families:
triangles, clustering, pagerank, components, k-core, degree statistics,
assortativity, Louvain, triad census (all 16 Davis–Leinhardt types, exact),
SBM block recovery, weighted betweenness, edge betweenness, configuration
model, coloring / MIS / matching / cover properties, and greedy
modularity.

```console
$ python3 bench/crosscheck.py
cross-check OK: n=2000 m=15980 — ... all match NetworkX
```

Notable pinned agreements:

| Algorithm | Agreement | Fixture |
|---|---|---|
| weighted betweenness | 2.8e-14 | weighted Karate |
| constraint (weighted) | 1.7e-16 | Karate |
| greedy modularity (CNM) | identical community sets, same Q | Karate |
| center / periphery sets | exact | Karate |
| wiener-index | exact (1351) | Karate |

## 4. Karate Club acceptance: every release

`bench/karate_check.py` validates the full command surface against the
published Karate Club answers (diameter 5, Q = 0.380670611, the vertex-0
bridge, ...). If a release changes any of them, it ships with a changelog
entry saying why.

## 5. Bad input

`bench/robust.py` gives BloodGraph wrong commands and thousands of damaged files. Each must end in a
message that names the problem. A changed byte anywhere in a `.bgraph` file is noticed by its checksum
(files written by version 0.41 or newer). The same test runs every command shown in these docs.

## 6. Large networks, full disks, old files

| Test | What it proves |
|---|---|
| `bench/scaling.py` | Every command runs on a network and on one four times as large. None may get much more than four times slower, except those that visit every pair of vertices by definition. |
| `bench/hard.py` | A full disk, too little memory, or Ctrl-C while saving ends in a message. The old file is untouched and nothing half-written is left. |
| `bench/interface.py` | Commands, columns, exit statuses, Python functions and files from earlier versions [stay the same](reference/stability.md). |
| `bench/steady.py` | [`--deterministic`](userguide/scale.md#the-same-answer-every-time) gives identical output with any number of threads. |

## How regressions are caught

A real example from the changelog:

!!! example "local_efficiency, release blocked"
    The first implementation's inner-loop accumulation produced inflated
    values. The acceptance harness caught the inflation **before
    release**; the fix shipped only after local efficiency matched
    `nx.local_efficiency` to 1e-6 on Karate.

And one that took three attempts:

!!! example "greedy modularity, shipped on the third try"
    Implemented twice and pulled twice. The third attempt was held to a
    higher bar: an independently written reference CNM had to reproduce
    BloodGraph's partition exactly (it caught a missing tie-break rule),
    Karate had to match NetworkX exactly, and both checks became
    permanent crosscheck coverage. Only then did it ship.

## What we don't claim

- Approximate modes (`diameter --approximate`, sampled betweenness) are
  documented as bounds/samples, not exact values.
- Community tie-breaking can reorder listing across implementations;
  the harness compares community *sets* and Q, and so should you.
- Where BloodGraph deviates from a NetworkX convention, the
  [reference](reference/index.md) states the convention explicitly.
