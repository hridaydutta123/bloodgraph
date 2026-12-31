---
description: "203,769 Bitcoin transactions: ranking the unlabelled payments around known criminal ones, and an honest answer about what the network adds to a detector."
---

# Triaging suspicious payments

!!! quote "The question"

    An analyst has a handful of transactions confirmed as criminal and a day's worth of
    unlabelled ones around them. **Which should a human look at first?** And the question the
    data science team asks next: do measures taken from the payment network make our detector
    better?

## The data

The [Elliptic dataset](https://www.kaggle.com/datasets/ellipticco/elliptic-data-set):
<!-- uc:number fraud-triage transactions --> Bitcoin transactions,
<!-- uc:number fraud-triage payments --> payments between them, 166 features per transaction,
and a label on <!-- uc:number fraud-triage labelled --> of them, of which
<!-- uc:number fraud-triage known_criminal --> are criminal. The transactions come in
<!-- uc:number fraud-triage batches --> batches, each about two weeks apart, and payments never
cross from one batch to another.

## What you run

Half of each batch's known criminal transactions are used as the seeds, and the rest of the
batch is ranked by how much importance reaches it from them.

```python
import bloodgraph as bg

g = bg.read("payments.csv")

for batch, known_bad in batches.items():
    score = g.pagerank(personalization=known_bad, threads=8)
    queue = sorted(score, key=score.get, reverse=True)[:100]   # what a human opens first
```

## Does it work?

Of the 100 transactions the ranking puts first, **<!-- uc:number fraud-triage precision_at_100 pct1 -->
are the hidden criminal ones.** Picking 100 out of the batch at random gives
<!-- uc:number fraud-triage precision_at_100_by_luck pct1 -->. So the queue is about
<!-- uc:number fraud-triage triage_lift x --> better than no queue at all — on data where no
feature of the transaction itself is used, only who paid whom.

## What the network does *not* do

We also tried the obvious next step: add network measures to the detector and see if it gets
better. It does not, really.

<!-- uc:answer fraud-triage model -->

The 166 features that ship with this dataset already include local aggregates of the
neighbourhood, so five more measures of the same neighbourhood add
<!-- uc:number fraud-triage f1_both f --> against <!-- uc:number fraud-triage f1_given f -->:
nothing you would ship a change for. We are leaving it on the page because the useful thing to
know about a tool is where it stops helping.

## What it cost

<!-- uc:times fraud-triage load triage features -->

The five measures of all <!-- uc:number fraud-triage transactions --> transactions — degree,
PageRank, k-core, triangles and the size of each transaction's connected group — take
<!-- uc:seconds fraud-triage features -->, <!-- uc:speedup fraud-triage features networkx -->
faster than NetworkX. The triage over all <!-- uc:number fraud-triage batches_used --> batches
takes <!-- uc:seconds fraud-triage triage -->, against
<!-- uc:seconds fraud-triage triage networkx --> for NetworkX.

## Checked against the usual tools

<!-- uc:checks fraud-triage -->
