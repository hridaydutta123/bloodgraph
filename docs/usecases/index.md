---
description: "Six real questions from six fields, answered on public data, timed against the tools those fields use today."
---

# Use cases

Benchmarks tell you how fast a library is on a famous dataset. They do not tell you whether it
helps with **your** work. So we took six questions that people really ask, found the public data
each one needs, and answered it end to end: from the file as it is published, to the table you
would put in a report.

Every case was then run again with the tools that field uses today, on the same machine and the
same file, and the answers were compared. Where another tool is faster or better, the page says
so.

<!-- uc:summary -->

<!-- uc:cards -->

## What the cases have in common

- **One file in, one answer out.** No cluster, no GPU, no notebook. The commands on each page
  are the whole of the work.
- **Public data.** Every file is a link away, and the script that turns it into a network is in
  the repository, under [`bench/usecases/`](https://github.com/hridaydutta123/bloodgraph/tree/master/bench/usecases).
- **Checked, not claimed.** Each answer is compared with NetworkX or igraph, and the comparison
  is printed on the page. A difference is reported as a difference.
- **The same machine as the benchmarks.** One desktop PC, an Intel i7-14700.
  [How we test](../benchmarks/method.md)

## Every task we measured

Times are the whole task, from the network in memory to the answer in hand. Lower is better; the
small number says how BloodGraph's time compares.

<!-- uc:table -->

## Where BloodGraph is not the answer

- **Weighted communities.** `communities` ignores link weights. In the shop case igraph's
  weighted Louvain finds a better split. If your links carry weights that matter, use igraph.
- **Small, shallow searches.** Reaching every package in a 59,414-package archive is a quick job
  for any C library; igraph does it faster than we do.
- **Pages of plots and statistics.** BloodGraph makes figures, but a notebook with pandas and
  matplotlib is still the better place to explore.
