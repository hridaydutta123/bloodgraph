---
description: "Bring edge lists, GraphML, Pajek, DOT and JSON into a compact binary store."
---

# Ingesting graphs

BloodGraph's native store is the `.bgraph` binary format (CSR adjacency +
optional names + optional weights). Every analysis command reads one; every
format below converts into one.

## Edge-list CSV → `.bgraph` with `import`

`import` is the workhorse. It streams a text edge list with a ~1 MiB buffer, so the file is never fully resident and a multi-GB
edge list imports in constant memory.

```console
$ bloodgraph import edges.csv -o net.bgraph
imported: n=34 m=156 in 0 ms -> net.bgraph
```

Format rules:

- Separators: `,`, whitespace, or tabs; mixed is fine.
- `#` lines are comments; a literal `-` as the filename reads stdin.
- **Weights**: a numeric third column becomes the weight (`--unweighted` ignores it)
  (defaults to 1.0 otherwise).
- **Directed**: pass `--directed` for digraphs.
- **Header rows**: a line like `src,dst` is auto-detected and skipped
  (conservatively: both columns must be non-numeric *and* named one of
  `src/dst/source/target/from/to/node/tail/head`).

```console
$ head -3 edges.csv
# Zachary karate club
0,1
0,2
```

## Other formats → `.bgraph` with `convert`

```console
$ bloodgraph convert network.graphml -o net.bgraph
converted: n=34 m=156 -> net.bgraph
```

The format is sniffed from the extension:

| Extension | Format | Notes |
|---|---|---|
| `.graphml` | GraphML | names, weights preserved |
| `.net` | Pajek | classic networks archive format |
| `.dot` / `.gv` | Graphviz DOT | |
| `.json` | node-link JSON | the NetworkX `node_link_data` shape |

## `.bgraph` → other formats with `export`

```console
$ bloodgraph export net.bgraph -o net.graphml
exported GraphML (34 vertices, 156 arcs) -> net.graphml
```

Targets by extension: `.graphml`, `.net`, `.dot`/`.gv`, `.json`
(node-link), `.csv` (edge list, includes weights when present).

!!! success "Round-trip guarantee"
    Every export reimports **losslessly**; this is verified in the
    permanent acceptance harness, not aspirational.

## The `.bgraph` format

Compact, little-endian, CSR adjacency:

```
"BGRAPH01" | n (u64) | m (u64) | name-table | offsets (u64 × n+1) | targets (u32 × m) | [weights f64 × m]
```

It is documented, stable, and deliberately simple enough to read from
Python with `struct`; the crosscheck harness does exactly that. Internal
arcs are stored both directions for undirected graphs, sorted per vertex.

## Verifying what you imported

```console
$ bloodgraph info net.bgraph          # n, m, directedness, bytes
$ bloodgraph stats net.bgraph         # degree summary + density
```

Common pitfalls:

- **Isolated vertices vanish** from an edge list (they have no edges);
  generate them explicitly or use `convert` from a format that lists nodes.
- **Reciprocal pairs**: importing a directed edge list without `--directed`
  merges `a→b` and `b→a` into one undirected edge.
- **Self-loops** are kept; note that some metrics (triangles, clustering)
  ignore them, matching NetworkX.
