---
description: "Three independent layers of checks, run on every push."
hide:
  - navigation
---

# Correctness

We treat correctness as a release gate, not a hope. Three independent
layers, all run on every push in CI.

## 1. Unit tests: hand-verified answers

**100 unit tests** where each expected value was computed by hand or from
first principles, not from the implementation being tested:

```console
$ blood test
ok listed=0 picked=100 executed=100 passed=100 failed=0
```

## 2. NetworkX crosscheck: independent implementation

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

## 3. Karate Club acceptance: every release

`bench/karate_check.py` validates the full command surface against the
published Karate Club answers (diameter 5, Q = 0.380670611, the vertex-0
bridge, ...). If a release changes any of them, it ships with a changelog
entry saying why.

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
