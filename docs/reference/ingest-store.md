---
description: "Import, convert, export and inspect graphs."
---

# Ingest & store

All examples use the Karate Club fixture (`bench/fixtures/karate.csv`,
34 vertices / 78 edges).

## `import`

```
import <network.csv> -o <out.bgraph> [--directed] [--weights | --unweighted] [--simple] [--compact]
```

Streams a text edge list into the native store. ~1 MiB read buffer, so the
file is never fully resident; constant memory regardless of input size.

| Flag | Meaning |
|---|---|
| `-o FILE` | output store (required) |
| `--directed` | treat edges as directed arcs |
| `--weights` | third column = weight. A weight that is not a number is reported with its line; a missing one is 1 |
| `--unweighted` | ignore the third column. Without either option, a numeric third CSV column is read as weights |
| `--compact` | keep only the vertex numbers that appear in the file |
| `--simple` | drop repeated edges and self-loops (unweighted lists) |

Accepted text: `,` / whitespace / tab separators; `#` comments; `-` =
stdin; header rows auto-skipped when both columns are non-numeric and
named src/dst/source/target/from/to/node/tail/head.

An undirected list may name the same edge twice, as `a b` and `b a`. Both copies are kept and
count towards degrees and triangles; the importer prints a note when it finds any. Add
`--simple` to keep one.

Vertex numbers with gaps: an unweighted list with ids 0, 1 and 5 gets vertices
0 to 5, where 2, 3 and 4 are isolated, as in igraph. They count in the number of
components, the density and the averages; the importer prints how many it added.
Add `--compact` to keep only the ids in the file, as NetworkX does. The ids are
then stored as names, which makes the file larger and slower to load.

Integer-ID files (dense 0..n-1) take a fast path that skips the ID-name
table. Cost: one pass, O(m). Streams.

**NetworkX equivalent**: building `nx.Graph()` + `add_edges_from`, but
streamed and persisted.

```console
$ bloodgraph import karate.csv -o k.bgraph
imported: n=34 m=156 in 0 ms -> k.bgraph
```

(`m` counts arcs: undirected edges are stored both directions.)

## `convert`

```
convert <in> -o <out.bgraph> [--directed]
```

GraphML (`.graphml`), Pajek (`.net`), Graphviz DOT (`.dot`/`.gv`),
node-link JSON (`.json`) → `.bgraph`, chosen by extension. Names, weights
and direction are read from the file; `--directed` forces a directed graph.

## `export`

```
export <g.bgraph> -o <out>
```

Inverse of `convert`. Extension picks the target: `.graphml`, `.net`,
`.dot`/`.gv`, `.json` (node-link), `.csv` (edge list with weights).
Every export reimports **losslessly**, verified by the acceptance
harness on every release.

**NetworkX equivalent**: `nx.write_graphml`, `nx.write_pajek`,
`nx.write_dot`, `nx.node_link_data`.

## `info`

```
info <g.bgraph>
```

| Column | Meaning |
|---|---|
| `vertices` | n |
| `arcs` | stored arcs (2m for undirected) |
| `directed` | yes/no |
| `named_vertices` | vertices with names (import kept an ID table) |
| `storage_bytes` | size of the `.bgraph` |

## `doctor`

```
doctor
```

Environment report: binary version, toolchain vintage, CPU features,
storage. No input; the first command to run when something behaves oddly.
