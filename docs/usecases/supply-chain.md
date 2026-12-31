---
description: "Debian's 59,414 packages: what breaks when one package breaks, and which packages hold the archive together."
---

# A software supply chain

!!! quote "The question"

    A maintainer is about to remove a library, or a security team has just seen an advisory for
    one. **If this package breaks, what else breaks?** And which packages, if any, hold the
    whole archive together?

## The data

Debian 12 "bookworm", `main`, for 64-bit PCs: the `Packages` file the archive publishes, turned
into one line per dependency. An arrow means *if this breaks, that breaks*.

```bash
# 8 MB, the same file your package manager reads
curl -O https://deb.debian.org/debian/dists/bookworm/main/binary-amd64/Packages.xz
python3 bench/usecases/data/debian.py   # one line per dependency
```

That gives <!-- uc:number supply-chain packages --> packages and
<!-- uc:number supply-chain arcs --> dependencies.

## What you run

```bash
bloodgraph import breaks.csv -o debian.bgraph --directed
bloodgraph reachability debian.bgraph --top 12
```

That is the whole job. `reachability` answers the question for **every package at once**, not
for one package at a time.

## What comes back

<!-- uc:answer supply-chain blast-radius-all -->

Nothing surprising at the top, and that is the point: the answer agrees with what a Debian
developer already knows, which is how you learn to trust it on the packages nobody has an
intuition for. Further down the list it is far less obvious.

Two more questions, one command each:

```bash
bloodgraph import breaks.csv -o archive-und.bgraph --simple   # --simple: 69 packages need each other
bloodgraph articulation archive-und.bgraph      # packages that would split the archive
bloodgraph kcore archive-und.bgraph --top 10    # how deep in the web each package sits
```

<!-- uc:number supply-chain articulation_points --> packages are cut points: remove one and some
group of packages is left with no path to the rest.

And from the other direction — what does installing one package drag in?

```bash
bloodgraph import depends.csv -o depends.bgraph --directed
bloodgraph bfs depends.bgraph --from ffmpeg      # needs the page's own data
```

<!-- uc:answer supply-chain one-package -->

## What it cost

<!-- uc:times supply-chain load blast-radius-all articulation kcore -->

**igraph is faster at the headline task here, and we are not going to hide it.** The archive is
small and shallow, which is the best case for a C library doing one search per package: it
finishes in <!-- uc:seconds supply-chain blast-radius-all igraph --> against our
<!-- uc:seconds supply-chain blast-radius-all -->. Against NetworkX the same task is
<!-- uc:speedup supply-chain blast-radius-all networkx --> faster, and the k-core is
<!-- uc:speedup supply-chain kcore networkx --> faster.

So why use BloodGraph here? Because all four answers above came from four commands, with no
Python, no package install, and nothing to keep in a notebook. On an archive this size that is
the whole value, and we would rather say that than dress up a 0.7-second difference.

## Checked against the usual tools

<!-- uc:checks supply-chain -->
