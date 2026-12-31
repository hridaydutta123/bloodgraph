---
description: "286,329 pages and 13 million internal links: which pages your own linking pushes to the top, which ones nobody can reach, and how deep the site is."
---

# The internal links of a website

!!! quote "The question"

    Anyone who runs a large site has the same four questions about its own linking.
    **Which pages does it push to the top? Which pages can a reader never arrive at? How many
    clicks deep is the site? And where would one new link from the front page do the most
    good?**

A documentation site, a shop with half a million products and an encyclopedia all have this
shape. We use the encyclopedia because you can download it.

## The data

Simple English Wikipedia, from the [Wikimedia dumps](https://dumps.wikimedia.org/simplewiki/):
the `page`, `pagelinks`, `linktarget` and `redirect` tables. Only articles, with redirects
followed to the article they point at.

<!-- uc:number site-links pages --> pages, <!-- uc:number site-links links --> links.

```bash
python3 bench/usecases/data/wiki.py          # page,page
bloodgraph import links.csv -o wiki.bgraph --directed --simple
```

## Which pages does the linking push to the top?

```bash
bloodgraph pagerank wiki.bgraph --top 12
```

<!-- uc:answer site-links pagerank -->

## Which pages can nobody arrive at?

```bash
bloodgraph degree wiki.bgraph --in --format csv | awk -F, '$2 == 0'
```

<!-- uc:number site-links orphans --> pages have nothing pointing at them. On a shop, that list
is the money: a product nothing links to is a product nobody browses into.

## How deep is the site?

```bash
bloodgraph bfs wiki.bgraph --from 232335   # the front page, so it needs the page's own data
```

<!-- uc:answer site-links hops-from-home -->

<!-- uc:number site-links more_than_three_clicks --> pages are more than three clicks from the
front page, and <!-- uc:number site-links unreachable_from_home --> cannot be reached from it at
all by following links.

## What would a new link do?

Point PageRank at the pages you are thinking of promoting and see where the attention lands:

```python
score = g.pagerank(personalization=pages_in_this_section, threads=8)
```

Each run takes <!-- uc:seconds site-links what-a-link-would-do --> on a 13-million-link site, so
trying twenty placements is a coffee-free exercise.

## What it cost

<!-- uc:times site-links load pagerank orphans hops-from-home what-a-link-would-do -->

One row in that chart goes against us, and it is worth understanding. **Listing the orphan
pages is slower here** (<!-- uc:seconds site-links orphans --> against
<!-- uc:seconds site-links orphans igraph --> for igraph) because the command starts a process,
opens the file and prints <!-- uc:number site-links pages --> rows, while igraph and NetworkX
are already holding the graph and just scan an array. For a job that small, that overhead is
the whole measurement. It flips the moment the work is real: ranking every page is level with
igraph and <!-- uc:speedup site-links pagerank networkx --> faster than NetworkX, from a cold
start.

## Checked against the usual tools

<!-- uc:checks site-links -->
