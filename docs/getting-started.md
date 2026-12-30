---
description: "Install one binary and analyze your first network in 60 seconds."
hide:
  - navigation
---

# Getting started

BloodGraph is one self-contained program with no dependencies. It runs on Linux (x86-64 and
ARM64), macOS 15 or newer (Apple silicon), and Windows.

## Install

### With pip

```console
$ pip install bloodgraph
```

This installs the `bloodgraph` command and the Python package:

```python
import bloodgraph as bg

g = bg.read("edges.txt")     # or bg.from_networkx(G)
g.pagerank(threads=8)
g.communities()
```

It needs Python 3.8 or newer. If pip answers `externally-managed-environment` (Ubuntu 24.04,
Debian 12, Homebrew), use a virtual environment:

```console
$ python3 -m venv env
$ env/bin/pip install bloodgraph
```

If it answers `No matching distribution found`, update pip first:
`python3 -m pip install --upgrade pip`.

### Release binary, without Python

For Linux x86-64 with glibc 2.34 or newer (Ubuntu 22.04, Debian 12, RHEL 9):

```console
$ curl -fsSLO https://github.com/hridaydutta123/bloodgraph/releases/latest/download/bloodgraph
$ chmod +x bloodgraph
$ ./bloodgraph doctor
```

### Build from source

You need [Clang](https://clang.llvm.org/) 16+ and the
[Blood](https://github.com/anomalyco/blood) toolchain:

```console
$ git clone https://github.com/hridaydutta123/bloodgraph.git
$ cd bloodgraph
$ curl -fsSLO https://github.com/anomalyco/blood/raw/HEAD/tools/install/install.sh && sh install.sh
$ blood build -o bloodgraph
```

### Verify

```console
$ ./bloodgraph doctor
```

prints an environment report (toolchain vintage, CPU features, storage).

## Your first graph in 60 seconds

Generate a scale-free network, find its top PageRank vertices, detect
communities, and take a look at it, all seeded and reproducible:

```console
$ bloodgraph generate --model barabasi-albert --nodes 10000 --m 3 --seed 42 -o net.bgraph
generated: n=10000 m=59988 in 3 ms -> net.bgraph

$ bloodgraph info net.bgraph
$ bloodgraph pagerank net.bgraph --top 5
$ bloodgraph communities net.bgraph --algorithm louvain
$ bloodgraph visualize net.bgraph -o net.html     # open in a browser
```

!!! tip "Machine-readable output everywhere"
    Add `--format json` (or `csv`, `tsv`, `jsonl`) to any analytic command:

    ```console
    $ bloodgraph pagerank net.bgraph --top 3 --format json
    [{"vertex": 345, "pagerank": 0.000713}, ...]
    ```

## Conventions used in these docs

- `g.bgraph`: BloodGraph's native graph store (a compact binary format;
  see [Ingesting graphs](userguide/ingest.md#the-bgraph-format)).
- Example commands use the [Karate Club graph](https://en.wikipedia.org/wiki/Zachary%27s_karate_club)
  (34 vertices, 78 edges) so every output here is short enough to read and
  matches what you get when you run it.
- Exit codes: `0` success, `1` data error, `2` usage error, `3`
  unimplemented. Diagnostics always go to **stderr**; data always to
  **stdout**, so piping never mixes them.

## Where next

- [Quickstart tour](tutorials/quickstart.md): 100k nodes end to end.
- [Ingesting graphs](userguide/ingest.md): CSV, GraphML, Pajek, DOT.
- [Command reference](reference/index.md): the full surface.
