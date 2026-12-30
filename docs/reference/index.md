---
description: "83 commands in 10 families, with one consistent interface."
---

# Command reference

83 commands across 10 families. Every command:

- reads a `.bgraph` graph (or ingests text on the fly),
- writes data to **stdout** and diagnostics to **stderr**,
- accepts `--format table|csv|tsv|json|jsonl`,
- accepts `--top N` to truncate per-vertex listings (highest scores first),
- exits `0` on success, `1` on a problem with the data, `2` on a wrong command or option. The
  message names the problem, and unknown options are refused, never ignored.

| Family | Commands | Page |
|---|---|---|
| Ingest & store | `import` `convert` `export` `info` `doctor` | [ingest-store](ingest-store.md) |
| Generators | `generate` | [generators](generators.md) |
| Centrality | `degree` `pagerank` `hits` `betweenness` `edge-betweenness` `closeness` `closeness-weighted` `harmonic` `eigenvector` `katz` `constraint` `strength` `average-neighbor-degree` | [centrality](centrality.md) |
| Structure | `components` `strongly-connected` `triangles` `clustering` `transitivity` `kcore` `ktruss` `assortativity` `reciprocity` `dyad-census` `triad-census` `density` `diameter` `radius` `center` `periphery` `eccentricity` `average-path-length` `wiener-index` `efficiency` `efficiency-per-vertex` `small-world` `spectral-radius` `bipartite` `bipartite-projection` `powerlaw-fit` `degree-distribution` `rich-club` | [structure](structure.md) |
| Communities | `communities` `conductance` `coverage` `modularity-score` | [communities](communities.md) |
| Paths & flows | `shortest-path` `bfs` `dijkstra` `mst` `max-flow` `has-cycle` `reachability` `neighbors` `edges` | [paths-flows](paths-flows.md) |
| Structure search | `coloring` `independent-set` `matching` `vertex-cover` | [structure-search](structure-search.md) |
| Link prediction & robustness | `link-score` `link-prediction` `robustness` `articulation` `bridges` | [link-robustness](link-robustness.md) |
| Transform & run | `filter` `sample` `analyze` `run` `benchmark` `plan` | [transform-run](transform-run.md) |
| Visualization | `visualize` | [visualization](visualization.md) |

## Global flags

| Flag | Meaning |
|---|---|
| `--format table\|csv\|tsv\|json\|jsonl` | output format (default table) |
| `--top N` | truncate per-vertex listings to the N highest scores |
| `--directed` | import/treat as directed |
| `--weighted` | use the weights (`--weights` when importing) |
| `--seed N` | deterministic generator runs |
| `--threads K` | parallel hot paths |
| `--membership` | emit vertex→group mapping |
| `--exact` | exact (unsampled / all-pairs) variants |
| `-o PATH` | output file |

!!! tip "Printable cheat sheet"
    [COMMANDS.md](../COMMANDS.md) is the original one-page reference, the
    same content, minus the worked examples.
