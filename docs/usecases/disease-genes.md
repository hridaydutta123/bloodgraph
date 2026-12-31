---
description: "259 diseases screened against the human protein network in 20 seconds: the standard network-medicine method, with the hidden genes put back."
---

# Finding genes behind a disease

!!! quote "The question"

    A lab knows some of the genes involved in a disease and has money to test a handful more.
    **Which genes should they try next?** The standard answer in network medicine: start from
    the genes you already know, let importance spread through the network of proteins that work
    together, and read off the ones that score highest.

The reason this case is here is not one disease. It is that a screen is never one disease: you
run it over everything you have, you re-run it when the network is updated, and you re-run it
again with the seeds held out to see whether you can believe it. That loop is where the time
goes.

## The data

| | |
|---|---|
| Network | [STRING v12.0](https://string-db.org), human, links of confidence 700 or higher: <!-- uc:number disease-genes proteins --> proteins, <!-- uc:number disease-genes links --> links |
| Genes known per disease | [DisGeNET by way of SNAP](https://snap.stanford.edu/biodata/datasets/10012/), <!-- uc:number disease-genes diseases --> diseases with at least 20 genes in the network |

## What you run

```python
import bloodgraph as bg

g = bg.read("links700.csv", weighted=True)        # 16,201 proteins

for disease, genes in known.items():              # 259 of them
    score = g.pagerank(personalization=genes, weighted=True, threads=8)
    best = sorted(score, key=score.get, reverse=True)[:100]
```

The graph is read once and stays in memory; each disease is one call.

## Does it actually find anything?

Half of each disease's known genes are hidden, the other half are used as the seeds, and we
check where the hidden ones come back. Two simpler ways of guessing are scored the same way.

| How the genes are ranked | In the top 100 | In the top 500 | Average place |
|---|---|---|---|
| **Spreading through the network** | **<!-- uc:number disease-genes recall_100_spread pct1 -->** | **<!-- uc:number disease-genes recall_500_spread pct1 -->** | **<!-- uc:number disease-genes mean_rank_spread -->** |
| Counting direct partners of the known genes | <!-- uc:number disease-genes recall_100_partners pct1 --> | <!-- uc:number disease-genes recall_500_partners pct1 --> | <!-- uc:number disease-genes mean_rank_partners --> |
| The proteins with the most links | <!-- uc:number disease-genes recall_100_links pct1 --> | <!-- uc:number disease-genes recall_500_links pct1 --> | <!-- uc:number disease-genes mean_rank_links --> |

Read that honestly. **In the top 100, counting direct partners does as well.** The difference
is everything below the top 100: a direct count has nothing at all to say about a gene that does
not touch a seed, and dumps it at the bottom, while spreading still ranks it. That is why the
average hidden gene sits at place <!-- uc:number disease-genes mean_rank_spread --> instead of
<!-- uc:number disease-genes mean_rank_partners --> out of 16,201.

![How many hidden genes come back, for three ways of ranking](../img/usecases/gene-recall.svg#only-light){ loading=lazy }
![How many hidden genes come back, for three ways of ranking](../img/usecases/gene-recall-dark.svg#only-dark){ loading=lazy }

The diseases where it worked best:

<!-- uc:answer disease-genes found -->

## What it cost

<!-- uc:times disease-genes load sweep -->

The whole screen — <!-- uc:number disease-genes diseases --> diseases, hidden genes and all —
takes <!-- uc:seconds disease-genes sweep -->, or
<!-- uc:number disease-genes seconds_per_disease_bloodgraph s --> a disease:
<!-- uc:speedup disease-genes sweep networkx --> faster than NetworkX and
<!-- uc:speedup disease-genes sweep igraph --> faster than igraph.

## Checked against the usual tools

<!-- uc:checks disease-genes -->

One thing worth knowing if you compare the numbers yourself: **NetworkX stops early by
default.** Run to convergence, its scores differ from BloodGraph's by
<!-- uc:number disease-genes bloodgraph_gap small -->; its own default answer differs from its
converged one by <!-- uc:number disease-genes networkx_default_gap small -->. BloodGraph is both
faster and closer to the exact answer.
