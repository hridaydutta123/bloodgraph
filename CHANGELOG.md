## 1.3.0 — 2027-01-01

### Added
- Python wrappers for the commands that produce a graph: `g.filter(min_degree=K)`,
  `g.sample(vertices=N, seed=S)` and `bg.Graph.generate(nodes=N, model=..., seed=S)` each return a
  new `Graph` whose file lives beside it and is freed with it. The results match the command line
  byte for byte, and `seed` makes `sample` and `generate` reproducible.

## 1.2.0 — 2027-01-01

### Added
- `communities --restarts N` (louvain). After the plain run the local moves run again from N-1
  more shuffles and the partition with the highest modularity wins; a tie keeps the plain run, so
  more restarts can only help, at about N times the time. On the graphs the audit flags, three
  restarts beat NetworkX's best of three seeds: 0.2998 against 0.2799 where a single run found
  0.2237. The Python call is `g.communities(restarts=N)`.

## 1.1.0 — 2027-01-01

### Added
- The Python package covers every analysis command. 38 new methods on `Graph`: the distance metrics
  (`radius`, `eccentricity`, `center`, `periphery`, `average_path_length`, `wiener_index`,
  `small_world`, `efficiency`, `efficiency_per_vertex`, `spectral_radius`), weighted and directed
  structure (`dijkstra`, `max_flow`, `mst`, `strength`, `constraint`, `average_neighbor_degree`,
  `assortativity`, `rich_club`, `degree_distribution`, `powerlaw_fit`, `dyad_census`,
  `triad_census`, `strong_components`, `has_cycle`, `articulation`, `bridges`, `edges`,
  `neighbors`), the partition and cover problems (`coloring`, `independent_set`, `matching`,
  `vertex_cover`, `bipartite`), the community scores (`conductance`, `coverage`,
  `modularity_score`), and links (`link_score`, `robustness`, `layout`). Each is tested against
  NetworkX or the command line itself, on graphs with named and tuple vertices, isolated vertices,
  and both directions.
- 73 Python functions are now part of the [stability promise](https://hridaydutta123.github.io/bloodgraph/reference/stability/),
  recorded by `bench/interface.py`.

## 1.0.1 — 2026-12-31

### Fixed
- Ctrl-C that arrived while a file was being finished could kill the program with exit status 139-style signal death
  instead of ending cleanly, even though the file was complete on the disk. The signal that outlives the save's
  watcher is now drained before the watcher closes, so a run that finished its work ends with status 0.
- `generate` asked for its memory after the worker threads had started. Under a tight memory limit the first thing
  to fail — sometimes the runtime's own sampler — could crash before the "needs at least" message. The check now
  runs before any thread starts, so the message always wins.

### Changed
- `communities --algorithm greedy` breaks exact ties by a one-step look-ahead: among merges worth the same gain it
  takes the one whose best follow-up merge is highest, on networks small enough that the look-ahead is cheap
  (≤ 200,000 vertices and ≤ 4,000,000 arcs). It finds a strictly better or equal partition than the lowest-index
  tie-break: on the Zachary karate club the greedy partition improves from modularity 0.4110 to 0.4143. Merges are
  unchanged wherever the best gain is unique.

## 1.0.0 — 2026-12-30

The first stable version. Commands, options, columns, exit statuses, Python functions and the `.bgraph` format
[stay as they are](https://hridaydutta123.github.io/bloodgraph/reference/stability/) in every 1.x version.

The program is the same as 0.45.0, which passed 57,300 comparisons with NetworkX, igraph and SciPy without a
mismatch, 12,000 damaged files and 192 interrupted saves, and installs from PyPI on Linux, Windows and Mac.

## 0.45.0 — 2026-12-30

The candidate for 1.0: every command on large networks, clear behavior when something runs out, and a promise of
what stays the same. From here on, only fixes until 1.0. (There was no 0.44.0 release.)

### Fixed
- `triad-census` counted repeated edges more than once. On networks with repeated edges its counts were wrong; they
  now match NetworkX. Networks imported with `--simple` were not affected.
- These commands took four times as long for a network twice the size, and did not finish on large ones:
  `strongly-connected`, `mst`, `dijkstra`, `max-flow`, `dyad-census`, `triad-census`, `rich-club`,
  `closeness-weighted`, `harmonic --weighted`, `betweenness --weighted`, `efficiency-per-vertex`, `spectral-radius`
  (directed), `coloring`, `independent-set` and `vertex-cover`. They use standard fast methods now. `mst` on a network
  of 262,000 vertices went from 31 s to 0.05 s; `strongly-connected` on 3.8 million vertices takes 0.7 s.
- `communities --algorithm greedy` is faster too, but still meant for small networks. Between two equally good merges
  it may choose differently than before.
- Too little memory ends in a message that says how much is needed, instead of a crash, where that can be known.
- Ctrl-C while a file is being saved leaves nothing half-written.
- `-o /dev/stdout` works, a link given to `-o` stays a link, and a replaced file keeps its permissions.

### Changed
- `.bgraph` files store weights as numbers instead of text. Weighted networks load twice as fast with half the
  memory. Files from every earlier version still open; earlier versions cannot open new weighted files.
- `bridges` and `edge-betweenness` name their columns `source` and `target`, as `edges` and `ktruss` do. They were
  `from`, `to` and `src`, `dst`.
- `bloodgraph help` exits with status 0.
- New files can be read by others, as `umask` allows. They were private to the user before.
- Files are flushed to the disk before they get their name. That adds about 0.8 s for each GB.
- `plan` counts the memory that loading takes.

### Added
- [What stays the same](https://hridaydutta123.github.io/bloodgraph/reference/stability/): commands, options,
  columns, exit statuses, Python functions and the `.bgraph` file are now a promise. `bench/interface.py` fails when
  one of them changes.
- `bench/hard.py` (full disk, little memory, Ctrl-C) and `bench/scaling.py` (every command at two sizes), on each push.

## 0.43.0 — 2026-12-30

Two missing analyses, and new comparisons with the current cuGraph.

### Added
- Personalized PageRank: `pagerank --from A,B`, with `--from-weights 3,1` to make some vertices count more. In
  Python, `pagerank(personalization=...)` takes a list or a dict, as in NetworkX.
- `ktruss`: the truss number of every edge, or with `--k K -o FILE` the K-truss as a network. In Python,
  `truss_numbers()` and `k_truss(k)`.

### Changed
- All comparisons with cuGraph were measured again, on its current version 26.12. The picture is the same. The GPU
  also wins the new analyses on the larger networks.
- PageRank may take 200 sweeps instead of 100, so that slow networks still reach the documented accuracy.

## 0.42.0 — 2026-12-30

The same answer every time.

### Added
- `--deterministic`: identical output on every run, with any number of threads. In Python, `deterministic=True`
  for `pagerank`, `betweenness` and `communities`. [What varies without it, and what it costs](https://hridaydutta123.github.io/bloodgraph/userguide/scale/#the-same-answer-every-time).
- `bench/steady.py`: runs every analysis with different numbers of threads and compares the output, on each push.

### Changed
- HITS, eigenvector and Katz scores no longer depend on the number of threads, with or without the option.

### Fixed
- Label propagation found poor groups when neighboring vertices had neighboring numbers. On eight networks with 12
  clear groups it reached a modularity of 0.00 to 0.32 with one thread; igraph and NetworkX reach 0.73 to 0.74, and
  now so does bloodgraph. Its results differ from earlier versions.

## 0.41.0 — 2026-12-30

The first step on the [road to 1.0](ROADMAP.md): clear and predictable.

### Changed
- A wrong command, option, value or file gets a message that names it, with a suggestion for typos.
- Options a command does not use are refused. `--deterministic`, `--memory-limit`, `--timeout`, `--quiet`
  and similar ones used to be accepted without doing anything. `benchmark --compare` is gone.
- Weights that are not numbers stop the import, with the line number. They used to become 1. The same goes
  for GraphML, JSON, DOT and Pajek files. A text third column that nobody asked for is ignored, with a note.
- Settings in `run` pipelines are checked: unknown names, bad numbers and unknown commands are errors.
- Shortest-path commands refuse negative weights, for which their method gives wrong answers.
- Exit status 3 is gone: 1 is a problem with the data, 2 a wrong command.

### Fixed
- A damaged `.bgraph` file could crash the program. It is now refused, and new files carry a checksum, so
  that any changed byte is noticed. Older files still open, and older versions open new files.
- `edge-betweenness --exact` and `betweenness --exact --weighted` still sampled 1,000 vertices on larger
  graphs. They now use all of them.
- `plan --algorithm X` listed every algorithm.
- A control character in a DOT file made the reader run forever.
- Headers with capitals, like `Source,Target`, are recognized.

### Added
- `import --unweighted` ignores a numeric third column. `--probability` is accepted, as the docs said.
- `bench/robust.py`: thousands of damaged files, and every command in the docs, on each push.

## 0.40.0 — 2026-12-30

### Python keeps the network loaded
The first analysis loads the graph into a helper process, and later ones reuse it. On LiveJournal (68
million links), connected components take 0.11 s per call instead of loading the file each time.
`g.close()`, or `with bg.read(...) as g:`, frees the memory.

### Figures for papers
`g.plot("network", "figure.pdf")` draws 18 kinds of figure as PDF or SVG, with no other package.
`bg.figures.panel` puts several in one file, and `bg.figures.degree_distributions` compares networks.
See the [gallery](https://hridaydutta123.github.io/bloodgraph/gallery/).

### Faster
- `hits`, `eigenvector` and `betweenness` with few samples on directed graphs. On LiveJournal: 4.8 to
  1.6 s, 2.2 to 1.4 s, and 28.5 to 6.4 s with 100 samples.
- Small graphs no longer start more threads than they can use.

### Fixed
- `eigenvector` on directed graphs without cycles could return wrong scores, or take very long. It now
  returns the exact limit that NetworkX's iteration moves towards.

### Added
- `layout`: x and y of every vertex. `clustering --average`.
- Python: `in_degree`, `degree_centrality`, `average_clustering`, `reachable`, `close`.

## 0.39.0 — 2026-12-30

### Faster
These commands used one core. They now use every core given with `--threads`. Times are for
LiveJournal (4.8 million vertices, 68 million arcs) with 28 threads:

| Command | 0.38.2 | 0.39.0 |
|---|---|---|
| `clustering --local` | 39.1 s | 1.3 s |
| `katz` | 31.7 s | 0.8 s |
| `hits` | 39.2 s | 5.1 s |
| `eigenvector` | 21.1 s | 2.5 s |
| `reciprocity` | 11.6 s | 0.5 s |

`triangles --per-vertex`, and PageRank on directed graphs, are faster too. Graph files load twice as
fast. In Python, results no longer pass through JSON.

### Added
- **Packages for macOS 15 and newer**, Apple silicon and Intel.
- `bfs --from V`: hops to every reachable vertex. `components --membership`: the component of
  every vertex.
- Python: `distances`, `clustering`, `vertex_triangles`, `component_sets`, `reciprocity`, `katz`.
- A comparison on [NVIDIA's nx-cugraph benchmark](https://hridaydutta123.github.io/bloodgraph/benchmarks/gpu/).

### Changed
- `hits` and `eigenvector` stop at a change of 1e-10 of the total score, not 1e-10 in absolute terms.
- Python: results are in the graph's vertex order, as in NetworkX, instead of highest first.

## 0.38.2 — 2026-12-30

### Fixed
- `pip install bloodgraph` found no package on most systems: 0.38.1 only had one for Linux
  x86-64 with glibc 2.34 or newer. There are now packages for:
  - older Linux and Alpine (such as Ubuntu 20.04, Debian 11 and RHEL 8), x86-64 and ARM64
  - Windows, x86-64
- Python 3.8 is supported.

The package for older Linux is a static build, about 40% slower at Louvain and k-core. pip picks
the faster one where it runs. Each package is installed and tested on its own system before
release. The full correctness audit runs on Linux, not yet on Windows. Mac packages are not ready yet.

## 0.38.1 — 2026-12-30

### Fixed
- The downloads of 0.38.0 and earlier did not start on Ubuntu 22.04, RHEL 9 and other systems
  with glibc older than 2.36. Releases now run on glibc 2.34 and newer, and are tested on
  Ubuntu 22.04, Rocky Linux 9 and Debian 12 before they are published.

## 0.38.0 — 2026-12-30

### Added
- **Python package**: `import bloodgraph as bg; bg.from_networkx(G).pagerank()`. No dependencies,
  and the engine is included. See `python/README.md`.
- `shortest-path` prints the path in every format, not only in tables.

- `import --compact` keeps only the vertex numbers that appear in the file, as NetworkX does.
  Without it, unused numbers become isolated vertices, as in igraph, and `import` now says how
  many. They add to component counts and lower the density and averages.

### Wrong results fixed
- `--from` and `--to` picked a vertex by its position in the file, not by its name. On graphs
  with text ids, or numbers with gaps, commands such as `shortest-path`, `dijkstra`, `neighbors`,
  `max-flow` and `link-score` could answer for a different vertex. They now take the names shown
  in the output, and an unknown name is an error.

## 0.37.0 — 2026-12-30

### Wrong results fixed
A new audit compares every command with NetworkX, igraph and SciPy (`bench/verify.py`).
These commands gave wrong answers in earlier versions. Run them again if you relied on them.

- Density was wrong: `stats` and `report` showed half the value on undirected graphs, and
  `density` showed double on directed ones.
- `hits` stopped before its scores had settled.
- `bridges` missed some of the bridges.
- `mst` covered only the first component.
- `conductance` counted the total degree twice.
- `link-score`: Adamic–Adar used log10 instead of the natural logarithm.
- `clustering --weighted-clustering` used a wrong formula; it is now Onnela's, as in NetworkX.
- `closeness` and `closeness-weighted` lacked the scaling for disconnected graphs.
- `closeness`, `closeness-weighted` and `harmonic` on directed graphs now measure distances
  to the vertex, as NetworkX does. **This changes directed results.**
- `betweenness --weighted` missed equally short paths whose lengths differed by rounding.
- `eigenvector` and `spectral-radius` were wrong on bipartite graphs, such as trees and stars.
- `powerlaw-fit` used a rough approximation; it is now the exact discrete fit, and matches igraph.
- `efficiency` was far too high on disconnected graphs, `assortativity` was wrong on directed
  graphs, `small-world` used a different baseline, and `rich-club` rounded to three digits.
- `edge-betweenness` crashed on small and disconnected graphs.
- `kcore`, `bipartite`, `edges` and isolated counts were wrong on directed graphs, and
  `has-cycle` on undirected ones.
- `clustering` and `transitivity` counted self-loops as neighbors.
- CSV and JSON export dropped some directed edges; Pajek and DOT dropped self-loops and weights.
- `convert` ignored the direction stated in the file, and some weights and labels.
- `generate --model random-regular` returned a Barabási–Albert graph.
- `coloring`, `independent-set`, `matching`, `vertex-cover`, `rich-club` and
  `bipartite-projection` now refuse directed graphs instead of answering wrongly.
- `vertex-cover` is now really at most twice the optimum, as documented.
- Unknown `--model` and `--strategy` names are errors instead of being ignored.
- Parallel PageRank could exceed its error limit on a busy machine (new in development,
  never in a released version).

### Fixed
- `--version` printed 0.6.0.
- **Louvain never aggregated communities**, so partitions were poor on anything but
  small graphs. It is now multi-level with refinement (Karate Q 0.361 -> 0.4198).
- **`communities` without `--algorithm` ran label propagation**, although Louvain was
  documented as the default. This also invalidated the published "Louvain" job
  benchmark, which has been withdrawn.
- Label propagation oscillated and left most vertices as singletons.
- Tab-separated edge lists (SNAP) are accepted.
- `import --weights` was documented but rejected.
- `import` now says when an edge list repeats edges, which count towards degrees and
  triangles. `--simple` drops the repeats and self-loops.
- One stray huge vertex id no longer allocates a slot for every id below it.
- `--profile` was ignored; it now reports load and compute time.

### Performance
- `--threads` now speeds up import, pagerank, components, kcore, triangles, clustering,
  betweenness, closeness, harmonic and communities.
- Importing com-LiveJournal: 12.1 s -> 2.6 s with 1 thread, 0.9 s with 8.
- Sampled betweenness traverses 16 sources at once on low-diameter graphs, and PageRank
  updates in place, starting in single precision.
- Louvain visits vertices in random windows: LiveJournal 1.7 s with 8 threads, at the same
  modularity as one thread.
- k-core peels several levels per round, and components runs in parallel from start to
  finish: up to 1.8x and 2.9x faster than the first benchmarked build.
- PageRank on undirected graphs uses over-relaxation when plain sweeps converge slowly:
  Orkut 1.38 s -> 0.70 s, LiveJournal 0.59 s -> 0.29 s, with a smaller error.
- Full exports and degree ranking are O(n log n) instead of O(n^2).

### Benchmarks
- `bench/scale_bench.py`: up to 117M edges against igraph, NetworKit, graph-tool,
  rustworkx, NetworkX and cuGraph. Results in `bench/SCALE_RESULTS.md`, including six
  networks added after the first round of tuning.

## 0.12.0 — 2026-12-27

### Commands
- `efficiency`: global and local network efficiency (Bertschinger et al.)
  — global validated vs NetworkX exactly; local (mean of induced-subgraph
  efficiencies) matches nx.local_efficiency to 1e-6 on Karate

### Fixed
- local_efficiency: complete rewrite after the first implementation's
  inner-loop accumulation and src-range bugs produced inflated values;
  the acceptance harness caught the inflation before release

## 0.13.0 — 2026-12-27

### Optimization pass (honest results)
- BA generation: half-edge buffer u64 → u32 (halves that buffer's share of
  peak RAM; measured 1M-node peak unchanged at ~104 MiB — the peak is
  dominated by edge list + CSR coexistence, so the ceiling dropped but
  the measured peak did not)
- sort_adjacency: scratch vec reuse instead of per-call allocation
  (neutral timing, fewer allocations)
- Both changes validated against the full battery (60 tests, crosscheck,
  karate acceptance)

## 0.15.0 — 2026-12-27

### Performance (measured at 1M nodes / 10M arcs)
- pagerank: 1.13 s → **0.73 s** (−35%)
- k-core: 0.82 s → **0.44 s** (−46%)
- components: 0.32 s → **0.18 s** (−44%)
- Technique: direct Vec indexing in hot loops, replacing bounds-checked
  `.get()?` calls (a Blood idiom; identical semantics, proven safe pattern
  already used by the parallel paths)

## 0.16.0 — 2026-12-27

### Fixed
- **Weighted `constraint`**: now matches NetworkX to machine precision
  (1.7e-16). Root cause of the two prior failed attempts: the witness
  weight p_vw was normalized by strength(v) when it should have been
  p_vw·p_uw with p_vw/s_v and p_uw/s_u — plus stale-mark false positives
  from missing unmark. Third rewrite validated on weighted + unweighted
  karate; permanently in the acceptance harness.

## 0.17.0 — 2026-12-28

### Commands
- `has-cycle`: directed cycle detection (Kahn's algorithm)
- `reachability`: forward reachability counts per vertex (directed)

## 0.18.0 — 2026-12-28

### Commands
- `density`: standalone density (matches nx.density)
- `modularity-score`: Louvain Q + community count
- `clustering --weighted-clustering`: weighted clustering coefficient
- `has-cycle`: directed cycle detection
- `reachability`: forward reachability counts

## 0.19.0 — 2026-12-28

### Interoperability
- GraphML export: `export -o out.graphml` writes standard GraphML for
  Cytoscape/Gephi/igraph
- GraphML import: `import in.graphml -o out.bgraph` reads standard
  GraphML files; roundtrip verified (34 vertices, 78 edges preserved)

## 0.20.0 — 2026-12-28

### Interoperability
- DOT (graphviz) import: reads .dot/.gv files, auto-detects
  directed/undirected from `digraph`/`graph` keyword
- Pajek (.net/.paj) import: reads Pajek format with *Vertices and
  *Arcs/*Edges sections
- Combined with existing: edge-list CSV (weighted/unweighted),
  node-link JSON, GraphML — 5 import formats + native .bgraph

### Export
- `export -o out.graphml`: standard GraphML for Cytoscape/Gephi/igraph
- `export -o out.csv`: weighted edge list
- `export -o out.json`: NetworkX node-link JSON

## 0.21.0 — 2026-12-28

### Commands
- `small-world`: Humphries-Gurney sigma coefficient with ER reference values
- `degree-distribution`: degree histogram export (degree, count pairs)
- `constraint --weighted`: weighted Burt constraint

## 0.22.0 — 2026-12-28

### Commands
- `dyad-census`: mutual/asymmetric/null dyad counts (directed)
- `strength`: vertex strength (sum of arc weights, weighted degree)
- `efficiency-per-vertex`: per-vertex local efficiency
- `efficiency` also reports mean local efficiency

## 0.23.0 — 2026-12-28

### Commands
- `closeness-weighted`: Dijkstra-based closeness using arc weights as distances

## 0.24.0 — 2026-12-28

### Commands
- \`powerlaw-fit\`: degree exponent gamma via MLE (Clauset et al.), KS statistic
- \`rich-club\`: rich-club coefficient per degree level
- \`small-world\`: sigma coefficient with ER reference
- \`degree-distribution\`: degree histogram export
- \`constraint --weighted\`: weighted Burt constraint

## 0.25.0 — 2026-12-28

### Commands
- `conductance`: per-community conductance (Louvain partition)
- `coverage`: fraction of arcs within communities
- Both community quality metrics

## 0.25.1 — 2026-12-28

### Fixed
- `communities --membership`: new per-vertex partition export (vertex, label, community)
- Acceptance harness now validates conductance + coverage against NetworkX on
  BloodGraph's own Louvain partition (machine precision) — the previous check
  compared across different partitions
- `--help` rewritten: full listing of all 60+ commands and flags

## 0.26.0 — 2026-12-28

### Commands
- `triad-census`: full 16-type Davis–Leinhardt triad census for directed
  graphs (NetworkX-identical vector ordering). Validated exact on random
  digraphs vs NetworkX; pure-null (003) triples derived combinatorially.
- `generate --model sbm`: stochastic block model generator
  (--blocks, --probability-in, --probability-out). Louvain recovers planted
  blocks exactly; permanent crosscheck coverage.
- `harmonic --weighted`: Dijkstra-based harmonic centrality on weighted
  graphs (matches reference to 5.3e-15).

### Fixed
- JSON output: strict JSON-number validation — cells like "007" or
  "1.2.3" are now quoted instead of emitted as invalid JSON.
- `AlgoError.NeedsDirected` with a clear message for directed-only commands.

## 0.27.0 — 2026-12-28

### Fixed (critical)
- **Pajek and DOT import produced corrupt graphs**: the CSR target array was
  never filled (every arc pointed at vertex 0) since these importers were
  added. Both now use a two-pass intern+fill and roundtrip exactly — verified
  against NetworkX (triangles, directed triad census). Unit regression tests
  added.
- DOT import now strips quotes and `;`/`[attrs]`; Pajek import reads
  quoted vertex labels and arc weights.

### Commands
- `export -o out.net`: Pajek export (reads back in NetworkX `read_pajek`).
- `export -o out.dot` / `.gv`: Graphviz DOT export.
- `convert` now sniffs GraphML / Pajek / DOT by extension (was GraphML-only).
- `modularity-score --per-community`: size, internal arcs and Q contribution
  per community.

## 0.28.0 — 2026-12-28

### Commands
- `degree-distribution --svg -o dist.svg`: publication-style two-panel
  figure — P(k) histogram and log–log CCDF — rendered entirely in Blood
  (white surface, single hue, recessive grid).

### Docs
- `--help` refreshed for all new commands and flags.

## 0.29.0 — 2026-12-28

### Commands
- `betweenness --weighted`: Brandes over Dijkstra shortest paths — matches
  `nx.betweenness_centrality(weight=...)` to 2.8e-14; permanent crosscheck.
- `coloring`: greedy first-fit over descending degree (properness asserted
  on every arc in the crosscheck).
- `independent-set`, `matching`, `vertex-cover`: greedy maximal/2-approx
  structure commands with `--membership` per-vertex listings.
- `--help` documents every flag of every command.

### Docs
- `docs/COMMANDS.md`: full per-command reference with notes, examples of
  the validation discipline for each family.

## 0.30.0 — 2026-12-28

### Commands
- `edge-betweenness`: Girvan–Newman edge scores over shortest paths —
  exact vs `nx.edge_betweenness_centrality` (1.4e-14 on the Karate Club);
  permanent crosscheck coverage.
- `generate --model configuration`: configuration-model null model from
  any input graph — stub-matching with clash-retry reshuffles, preserves
  the degree sequence exactly (parallel edges permitted, as in
  `nx.configuration_model`).

### Docs
- README rebuilt to a top-tier-repository layout: wordmark, badge row,
  working demo first, library comparison table, feature groups,
  validation gates, contributing + license.

## 0.31.0 — 2026-12-28

### Fixed
- **Header-row CSVs silently corrupted graphs**: a `src,dst` header became
  two fake vertices plus a fake edge. All import paths (dense, string-ID,
  weighted) now auto-detect and skip conservative header rows
  (both columns non-numeric *and* named src/dst/source/target/from/to/
  node/tail/head — never misfires on real data).

### Commands
- \`average-neighbor-degree\`: knn(v), exact vs NetworkX.
- \`bipartite [--membership]\`: BFS 2-coloring check with odd-cycle conflict
  vertex; \`--membership\` lists the two sides.

## 0.32.0 — 2026-12-28

### Commands
- \`bipartite-projection [--side 0] -o out.bgraph\`: weighted one-mode
  projection of bipartite graphs — weight = number of shared opposite-side
  neighbors, exact vs \`nx.weighted_projected_graph\`.
- \`transitivity\`: NetworkX-compatible alias for global clustering.
- \`katz --weighted\`: arc-weighted Katz via weighted transpose; matches
  NetworkX at the same alpha to 2.1e-8.

## 0.33.0 — 2026-12-28

### Commands
- \`diameter --exact\`: exact diameter (all-pairs BFS).
- \`radius\`, \`center\`, \`periphery\`: eccentricity extrema — center/periphery
  vertex sets match NetworkX exactly.
- \`wiener-index\`: sum of shortest-path distances over all unordered pairs
  (matches nx.wiener_index). Permanent acceptance coverage on the Karate
  fixture.

## 0.36.0 — 2026-12-29

### Commands
- `report <g.bgraph> [-o out.md] [--html]`: one-shot profile card over a
  single graph load — overview, structure, communities with Q, key
  vertices. Markdown by default; `--html` writes a self-contained page
  with an inline network drawing for graphs up to 2000 vertices.
  Directed stores skip the undirected-only sections instead of failing.

### Robustness
- Degenerate-input sweep (`scripts/degenerate_sweep.sh`, now in CI):
  every command against empty / single-vertex / self-loop / disconnected
  / truncated stores. The first run found 66 crashes with three root
  causes, all fixed: `graph.load` read tables before validating the file
  length (clean TooShort now, overflow-safe divisibility checks);
  `vertex-cover` double-counted a picked vertex's own self-loop;
  `coloring` never selected on all-degree-0 graphs. 396 pairs sweep
  clean; two regression tests added (89 unit tests).

## 0.35.0 — 2026-12-29

### Benchmarks
- Job-level benchmark suite (`bench/job_bench.py`) measuring whole tasks,
  cold process: startup + graph build + analysis + output, with peak RSS.
  Recorded on the same box: bloodgraph completes "top-5 pagerank +
  Louvain + export" on a 100k-node scale-free network in 0.54 s vs 25.4 s
  (igraph) and 257.5 s (NetworkX); pagerank at 1M vertices / 10M arcs runs
  in 0.52 s from a 94 MiB resident graph vs 31.5 s / 2740 MiB (NetworkX).
  The 2026-12-26 note claiming NetworkX could not complete pagerank at 1M
  is superseded by measurement. Companion figure `docs/img/job_bench.png`;
  results recorded in bench/RESULTS.md, docs/benchmarks.md, README.

## 0.34.1 — 2026-12-29

### Fixed
- \`generate\` help advertised \`--probability P\` but the parser only
  accepts \`--prob\` — help text corrected.
- \`link-score\` / \`link-prediction\` help described a \`--method\` flag
  that does not exist; both take \`--from V --to W\` and score all four
  predictors at once. Help text corrected.
- \`triad-census\` trapped (u64 underflow computing C(n,3)) on graphs
  with fewer than 3 vertices; now returns an all-zero census. Unit-tested
  on the empty graph.

### Docs
- Documentation site (MkDocs Material) — user guide, per-command reference
  with NetworkX equivalents, tutorials, gallery, benchmarks, correctness
  pages; GitHub Pages deploy workflow.

## 0.34.0 — 2026-12-29

### Commands
- \`communities --algorithm greedy\` (alias \`greedy-modularity\`):
  Clauset–Newman–Moore greedy modularity agglomeration — third attempt,
  shipped only after it earned trust. Deterministic tie-breaking (equal
  gains resolve to the smallest community-pair key; the first draft
  omitted the tie rule and was caught by an independently written
  reference implementation before release). Karate: identical community
  sets and identical Q (0.380670611) to NetworkX; a 500-node BA graph
  matches the reference CNM partition exactly. Permanent crosscheck
  coverage on the two-cliques and Karate fixtures.

### Tests
- 86 unit tests; crosscheck now pins greedy modularity on Karate
  (partition sizes [8, 9, 17], Q vs nx to 1e-9).

## Roadmap (deferred)

- Parallel exact betweenness: prototype produced incorrect results under
  par_map/closure quirks — sequential `--exact` is the validated path.
- Out-of-core (external-memory) execution and spectral methods.

# Changelog

## 0.4.1 — 2026-12-27

### Interop
- `import` now reads NetworkX-compatible node-link JSON directly
  (`bg import net.json -o net.bgraph`); export/import roundtrip and
  distances validated in the Karate acceptance test. Bug found by that
  test and fixed: imported arcs defaulted to weight 0, zeroing Dijkstra.

## 0.5.0 — 2026-12-27

### Visualization, rebuilt dependency-free
- Removed the Cytoscape.js dependency entirely. `visualize` HTML is now
  fully self-contained: the Fruchterman–Reingold layout runs in pure Blood,
  the SVG is embedded, and pan/zoom is ~10 lines of vanilla JS. Works
  offline.
- Layout benchmark vs NetworkX spring_layout and igraph FR
  (bench/LAYOUT_RESULTS.md): BloodGraph 5k nodes 3.1 s (load + layout +
  SVG) vs NetworkX 39.3 s — 13× faster, ahead of igraph FR (1.9 s) once
  load/emission is included.

### Generators
- `random_regular`: pairing model with rejection sampling (d-regular with
  isolated-vertex and complete/star fallbacks)

## 0.6.0 — 2026-12-27

### Algorithms
- `constraint`: Burt's constraint (structural holes) — validated against
  NetworkX to machine precision

### Export
- Weighted CSV export (`export ... -o out.csv`): source,target,weight —
  imports back losslessly

## 0.5.0 — 2026-12-27
- Parallel exact betweenness: prototype produced incorrect partitions under
  the pinned compiler's par_map/closure quirks — sequential `--exact`
  (all-pairs Brandes) is the validated path.
- Greedy Newman modularity: implemented twice, pulled twice — the pinned
  Blood 0.0.23 compiler's cross-loop Vec-read visibility makes the merge
  bookkeeping untrustworthy. Louvain (validated vs NetworkX) covers
  community detection. Revisit when Blood matures.
- Greedy Newman modularity: implemented twice, pulled twice — the pinned
  Blood 0.0.23 compiler's cross-loop Vec-read visibility makes the merge
  bookkeeping untrustworthy. Louvain (validated vs NetworkX) covers
  community detection. Revisit when Blood matures.

## 0.4.0 — 2026-12-27

### Algorithms
- `katz`: Katz centrality with deterministic alpha (0.85/max-degree,
  provably convergent); matches NetworkX to machine precision
- `export`: node-link JSON (NetworkX `node_link_graph` compatible,
  weighted arcs included)

## 0.3.0 — 2026-12-27

### Visualizations
- `visualize` command: interactive Cytoscape.js HTML viewer (cose
  force-directed layout, degree-sized nodes, Louvain community colors,
  dark theme) and dependency-free static SVG (pure-Blood
  Fruchterman–Reingold layout, community colors, top-degree labels;
  circular fallback beyond 5k vertices)

## 0.2.0 — 2026-12-26

First public release. CLI-only scope (no GUI by design).

### Storage & ingestion
- `.bgraph` v1 native format: 24-byte header, CSR with u64 offsets and u32
  arc targets — zero overhead over raw adjacency data.
- Streaming edge-list import (CSV / space-separated / stdin via `-`),
  ~1 MiB buffer, text never fully resident.
- Dense integer-id fast path: no interning table when ids form a
  near-contiguous range.
- GraphML import (`convert`).
- Deterministic generators: Barabási-Albert (exact linear preferential
  attachment via Fenwick degree sampler) and Erdős-Rényi.

### Algorithms
- centrality: PageRank (sequential + parallel), betweenness (sampled
  Brandes), closeness, eigenvector
- structure: connected components, triangles, global clustering, k-core
  decomposition, degree assortativity, diameter (double sweep), shortest
  paths, communities (label propagation + Louvain), robustness simulation
- batch: `analyze` (one load, many algorithms), `run experiment.toml`
  declarative pipelines

### Engineering
- 51 unit tests + NetworkX cross-validation of 9 algorithm families
  (`bench/crosscheck.py`; canonical Karate Club acceptance vs NetworkX AND igraph (`bench/karate_check.py`))
- recorded head-to-head results vs NetworkX and python-igraph
  (`bench/RESULTS.md`)
- 5 output formats: table, CSV, TSV, JSON, JSON Lines; stdout/stderr split;
  distinct exit codes for usage / data / unimplemented errors

### Expansion rounds (same release)
- directed: strongly connected components (Tarjan), HITS, reciprocity
- per-vertex: local clustering, eccentricity, average path length,
  harmonic centrality, degree centrality
- graph theory: articulation points, bridges, max-flow/min-cut
  (Edmonds-Karp, weighted capacities), minimum spanning tree (Prim),
  weighted shortest paths (Dijkstra)
- link prediction: common neighbors, Jaccard, Adamic-Adar, resource
  allocation, preferential attachment
- generators: Watts–Strogatz, complete, star, 2D grid
- canonical acceptance test: Zachary Karate Club validated against
  NetworkX AND igraph including literature values (bench/karate_check.py)

### Known limitations
- Blood 0.0.23 (pre-alpha) intermittently traps during test compilation;
  `scripts/bt.sh` retries. Not a BloodGraph code defect.
- `--threads > 1` parallel paths are correctness-validated but not yet
  faster than sequential at 1M-vertex scale (preprocessing dominates).
- Out-of-core (external-memory) execution is planned, not implemented.
