# Changelog

## 0.1.0 — 2026-12-26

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
- 28 unit tests + NetworkX cross-validation of 9 algorithm families
  (`bench/crosscheck.py`)
- recorded head-to-head results vs NetworkX and python-igraph
  (`bench/RESULTS.md`)
- 5 output formats: table, CSV, TSV, JSON, JSON Lines; stdout/stderr split;
  distinct exit codes for usage / data / unimplemented errors

### Known limitations
- Blood 0.0.23 (pre-alpha) intermittently traps during test compilation;
  `scripts/bt.sh` retries. Not a BloodGraph code defect.
- `--threads > 1` parallel paths are correctness-validated but not yet
  faster than sequential at 1M-vertex scale (preprocessing dominates).
- Out-of-core (external-memory) execution is planned, not implemented.
