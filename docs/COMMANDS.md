---
description: "The whole command surface on a single page."
---

# Command reference

Every command reads a `.bgraph` graph (or ingests text on the fly) and writes
to stdout. `--format table|csv|tsv|json|jsonl` works everywhere; diagnostics
go to stderr. `--top N` truncates per-vertex listings to the N highest
scores. `--threads K` uses K processor threads, and `--deterministic` makes the output
[identical on every run](userguide/scale.md#the-same-answer-every-time). Exit codes: 1 problem with the data, 2 wrong command or option.

## Ingest / store

| Command | What it does |
|---|---|
| `import <csv> -o out.bgraph [--directed] [--weights \| --unweighted]` | Streams a text edge list (~1 MiB buffer, never fully resident). `src,dst` or space-separated; `#` comments; `-` reads stdin. A numeric 3rd CSV column is the weight; `--weights` insists on it, `--unweighted` ignores it; integer-id files take the dense fast path (no ID table). Header rows like `src,dst` are auto-detected and skipped (conservative: both columns must be non-numeric and named src/dst/source/target/from/to/node/tail/head). |
| `convert <in> -o out.bgraph [--directed]` | GraphML / Pajek `.net` / Graphviz DOT / node-link JSON → `.bgraph`, sniffed by extension. |
| `export <g.bgraph> -o out` | To GraphML (`.graphml`), Pajek (`.net`), DOT (`.dot`/`.gv`), node-link JSON (default), or weighted CSV (`.csv`). All exports reimport losslessly (verified in the acceptance harness). |
| `info` | Storage summary: n, m, directedness, bytes. |
| `doctor` | Environment report. |

## Centrality

| Command | Notes |
|---|---|
| `degree [--centrality] [--model in]` | Degree / Freeman centrality / in-degree. |
| `pagerank [--weighted] [--from A,B] [--from-weights 3,1]` | Power iteration, L1 tol 1e-8. `--from` ranks as seen from these vertices (personalized PageRank). |
| `hits` | Hubs & authorities. |
| `betweenness [--samples N] [--exact] [--weighted]` | Brandes. `--exact` = all sources; `--weighted` = Dijkstra shortest paths (matches `nx.betweenness_centrality(weight=...)` to 1e-14). |
| `edge-betweenness [--top N]` | Girvan–Newman edge scores over shortest paths (exact vs `nx.edge_betweenness_centrality`). |
| `closeness` / `closeness-weighted` | Unweighted / Dijkstra closeness. |
| `harmonic [--weighted]` | Harmonic centrality, unweighted or weighted. |
| `eigenvector` | Power iteration. |
| `katz [--weighted]` | Attenuated walks; weighted uses arc weights via a weighted transpose (α = 0.5/λmax bound). |
| `constraint [--weighted]` | Burt structural holes (matches NetworkX to 1.7e-16). |
| `strength` | Weighted degree. |

## Structure

| Command | Notes |
|---|---|
| `components` / `strongly-connected` | Union-Find / iterative Tarjan. |
| `triangles [--per-vertex]` | Sorted-adjacency counting. |
| `clustering [--local\|--average]` | Global / per-vertex / weighted. `transitivity` is a NetworkX-compatible alias. |
| `kcore` | Batagelj–Zaversnik. |
| `ktruss [--k K -o out.bgraph]` | Truss number of every edge; with `--k`, saves the K-truss as a network. |
| `assortativity`, `reciprocity`, `dyad-census` | Degree correlation, directed reciprocity, dyad classes. |
| `average-neighbor-degree` | knn(v): mean neighbor degree (exact vs NetworkX). |
| `bipartite [--membership]` | BFS 2-coloring check; reports an odd-cycle conflict vertex when not bipartite. |
| `bipartite-projection [--side 0] -o out.bgraph` | Weighted one-mode projection of a bipartite graph. Pairs of same-side vertices joined with weight = shared opposite-side neighbors (matches `nx.weighted_projected_graph`). |
| `triad-census` | 16-type Davis–Leinhardt census (directed; NetworkX-identical ordering). |
| `rich-club`, `degree-distribution [--svg]`, `powerlaw-fit` | Tail diagnostics. `--svg` renders a publication figure: P(k) histogram + log–log CCDF. |
| `density`, `diameter --approximate`, `diameter --exact`, `eccentricity`, `average-path-length`, `radius`, `center`, `periphery`, `wiener-index`, `small-world`, `spectral-radius`, `efficiency`, `efficiency-per-vertex`, `reachability` | Global structure. Exact distance metrics are all-pairs BFS and match NetworkX exactly (verified in the acceptance harness). |
| `shortest-path --from V --to W`, `bfs --from V`, `dijkstra --from V`, `mst`, `max-flow --from V --to W` | Paths, minimum spanning tree (Prim), maximum flow (Dinic). |
| `articulation`, `bridges`, `has-cycle`, `neighbors --from V`, `edges [--weighted]` | Cut structure and adjacency. |
| `coloring` | Greedy first-fit over descending degree; proper by construction. `--membership` lists per-vertex colors. |
| `independent-set` | Greedy maximal independent set (min-degree first). |
| `matching` | Greedy maximal matching. |
| `vertex-cover` | At most twice the optimum: the smaller of the greedy and the matching cover. |

## Communities

| Command | Notes |
|---|---|
| `communities [--algorithm label-prop\|louvain\|greedy] [--membership] [--restarts N]` | Partition detection; `greedy` = Clauset–Newman–Moore greedy modularity. `--membership` exports vertex→community. `--restarts N` (louvain) runs the local moves from N-1 more shuffles and keeps the best partition; ties keep the plain run, so it can only help, at about N times the time. |
| `conductance`, `coverage`, `modularity-score [--per-community]` | Partition quality on the Louvain partition. |

## Link prediction / robustness

`link-score --from V --to W` (all scores for one pair), `link-prediction` (same),
`robustness [--strategy degree|betweenness|random]`.

## Transform / generate / run

| Command | Notes |
|---|---|
| `filter --min-degree K -o out.bgraph` | Induced subgraph on degree ≥ K. |
| `sample --vertices N -o out.bgraph` | Deterministic stride sample. |
| `generate --model M --nodes N -o out.bgraph` | `barabasi-albert` (Fenwick linear preferential attachment), `erdos-renyi` (`--probability`), `watts-strogatz` (`--m`, `--probability` = β), `sbm` (`--blocks`, `--probability-in`, `--probability-out`), `complete`, `star`, `grid`, `random-regular`. All seeded via `--seed`. |
| `visualize [-o out.html] [--svg -o out.svg]` | Interactive self-contained HTML (FR layout, pan/zoom) or publication SVG. >5k vertices fall back to circular layout. |
| `analyze --algorithms a,b,c` | Batch metrics, one load. |
| `report <g.bgraph> [-o out.md] [--html]` | One-shot profile card: overview, structure, communities with Q, key vertices; `--html` is a self-contained page with an inline network SVG (n ≤ 2000). |
| `run <pipeline.toml>` | Declarative batch: graph loaded once. |
| `benchmark`, `plan --algorithm A` | Timing report / resource estimate. |

How every command is checked: [Correctness](correctness.md).
