---
description: "Coloring, independent sets, matchings and covers."
---

# Structure search

Combinatorial optimizers; all greedy/approximation with stated guarantees,
all deterministic.

## `coloring`

```
coloring <g.bgraph> [--per-vertex]
```

Greedy graph coloring (Welsh–Powell style: largest-degree-first). Reports
the number of colors; `--per-vertex` lists each vertex's color. This is an
upper bound on the chromatic number (the standard greedy
guarantee is Δ+1).

**nx**: `nx.greedy_color` (same family; color counts may differ by
heuristic order).

## `independent-set`

```
independent-set <g.bgraph> [--per-vertex]
```

Maximal independent set (greedy). Guaranteed maximal, not maximum.
**nx**: `nx.maximal_independent_set` (same guarantee, possibly a different
set; both are order-dependent heuristics).

## `matching`

```
matching <g.bgraph> [--per-vertex]
```

Maximal matching (greedy). At least half the maximum-cardinality
matching, the classic ½-approximation. **nx**:
`nx.maximal_matching`.

## `vertex-cover`

```
vertex-cover <g.bgraph>
```

Greedy max-degree 2-approximation. The set size is at most twice the
optimum vertex cover. Pairs naturally with `matching` (any maximal
matching's endpoints form a 2-cover).

## Determinism note

All four are deterministic (fixed tie-breaking), so the same graph gives
the same answer every run, safe to assert on in CI or to diff in review.
