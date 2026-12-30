---
description: "License, citation and acknowledgments."
hide:
  - navigation
---

# About BloodGraph

BloodGraph is a CLI-first network science engine: one self-contained binary that
ingests, analyzes, visualizes and exports graphs, with NetworkX-validated
correctness and published benchmarks.

- **Source**: [github.com/hridaydutta123/bloodgraph](https://github.com/hridaydutta123/bloodgraph)
- **License**: [MIT](https://github.com/hridaydutta123/bloodgraph/blob/master/LICENSE)
- **Changelog**: every command, fix and optimization pass is recorded in
  [CHANGELOG.md](https://github.com/hridaydutta123/bloodgraph/blob/master/CHANGELOG.md)
, including the honest entries about implementations that were pulled
  instead of shipped.
- **Releases**: [GitHub Releases](https://github.com/hridaydutta123/bloodgraph/releases)
  ships the Linux binary and the Python packages.

## Citing

If BloodGraph was useful in research, cite the repository:

```bibtex
@software{bloodgraph,
  author  = {Dutta, Hridoy Sankar},
  title   = {BloodGraph: CLI network science engine},
  url     = {https://github.com/hridaydutta123/bloodgraph},
}
```

## Acknowledgments

Built with the [Blood](https://github.com/anomalyco/blood) language and
toolchain. Correctness benchmarks compare against
[NetworkX](https://networkx.org) and [python-igraph](https://python.igraph.org).
