---
description: "Coloring, independent sets, matchings and covers."
---

# Structure search

Combinatorial optimizers; all greedy/approximation with stated guarantees,
all deterministic, all for undirected graphs.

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

The smaller of two covers: greedy by degree, and both ends of a maximal
matching. The second is never more than twice the optimum, so neither is the
result.

## Determinism note

All four are deterministic (fixed tie-breaking), so the same graph gives
the same answer every run, safe to assert on in CI or to diff in review.
