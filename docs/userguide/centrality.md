---
description: "Find out who matters in a network, and by which definition."
---

# Centrality

*Who matters in this network?* BloodGraph ships the full standard menu,
each with a NetworkX-validated implementation:

| Command | Answers | Weighted? |
|---|---|---|
| `degree --centrality` | who is most connected | — |
| `strength` | who carries the most weight | ✓ |
| `pagerank` | who accumulates walks (Google's ranking) | ✓ `--weighted` |
| `eigenvector` | who is connected to other central vertices | — |
| `katz` | eigenvector with attenuation for weakly-connected graphs | ✓ `--weighted` |
| `hits` | separate hubs and authorities (bipartite-ish structure) | — |
| `betweenness` | who sits on many shortest paths | ✓ `--weighted` |
| `edge-betweenness` | which *edges* carry the traffic | — |
| `closeness` / `closeness-weighted` | who is close to everyone | weighted variant |
| `harmonic` | closeness that tolerates disconnected graphs | ✓ `--weighted` |
| `average-neighbor-degree` | how well-connected my neighbors are | — |
| `constraint` | Burt's structural holes: who bridges disconnected groups | ✓ `--weighted` |

## Choosing one

- **Influence spread** → `pagerank` (robust default) or `eigenvector`.
- **What matters to a few vertices you know** → `pagerank --from A,B`
  (personalized PageRank).
- **Gatekeepers / brokers** → `betweenness`, then `constraint` for the
  structural-holes view.
- **Diffusion speed** → `closeness` (use `harmonic` if the graph might be
  disconnected).
- **Weighted data** → `strength` first (sanity check), then the `--weighted`
  variants; weighted interpretations are documented per command in the
  [reference](../reference/centrality.md).

## Reading the output

Every per-vertex command sorts descending and truncates with `--top N`:

```console
$ bloodgraph pagerank karate.bgraph --top 5
```

```
vertex  pagerank
------  -------------------
33      0.1009191800291753
0       0.0969972878635877
32      0.07169322420013981
2       0.05707850942938719
1       0.05287692477261301
```

On Karate, vertices 0, 33 (the two factions' administrators) and 32 lead, the textbook result.

## Machine-readable pipelines

```console
$ bloodgraph betweenness net.bgraph --exact --format json | jq '.[0:3]'
$ bloodgraph pagerank net.bgraph --top 100 --format csv > pr.csv
```

## Performance notes

- `betweenness` defaults to approximate sampling (`--samples N`); pass
  `--exact` for all-sources Brandes; exactness costs O(n·m).
- Iterative methods (`pagerank`, `eigenvector`, `katz`) converge to L1
  tolerance 1e-8; on million-vertex graphs see [scale](scale.md) for
  timing and `plan` for memory estimates.
