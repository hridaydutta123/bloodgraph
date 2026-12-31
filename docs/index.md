---
title: BloodGraph
template: home.html
description: "Fast network analysis in a single download. Find influencers, communities and weak points in graphs with millions of connections."
hide:
  - navigation
  - toc
  - footer
---

<div class="stats">
<div class="stat"><span class="n">66/66</span><span class="l">CPU speed tests won</span></div>
<div class="stat"><span class="n">117M</span><span class="l">edges on a desktop PC</span></div>
<div class="stat"><span class="n">&lt; 2 s</span><span class="l">35M-edge file to PageRank</span></div>
<div class="stat"><span class="n">83</span><span class="l">commands built in</span></div>
<div class="stat"><span class="n">0</span><span class="l">packages to install</span></div>
</div>

## GPU-class speed, on a CPU

<p class="lead">On a social network with 35 million connections, BloodGraph finished all six analyses ahead of every CPU engine we tested, and at or ahead of the speed of NVIDIA cuGraph on an entry-level RTX 4060.</p>

<!-- bench:chart -->

<p class="more" markdown>Time to finish; shorter is better. Bars are scaled per analysis. Intel i7-14700, com-LiveJournal. [See every result](benchmarks/index.md)</p>

## Six questions, six fields

<p class="lead">Not benchmarks on famous datasets: real questions, public data, and the answer
end to end. Each one is timed against the tool that field uses today, and says where that tool
wins.</p>

<!-- uc:cards home -->

<p class="more" markdown>[See how each one was measured](usecases/index.md)</p>

## From raw data to finished figure

<p class="lead">One tool replaces the scripts, notebooks and converters in between.</p>

<div class="grid cards" markdown>

-   :material-database-import:{ .lg .middle } **Bring any network**

    ---

    Load CSV, GraphML, Pajek, DOT or JSON, and export to the tools your
    team already uses.

-   :material-chart-line:{ .lg .middle } **Find what matters**

    ---

    Influencers, communities, bottlenecks, shortest paths and weak points,
    each one command away.

-   :material-vector-circle:{ .lg .middle } **Show the result**

    ---

    Interactive HTML to explore, and clean SVG for papers and slides, in
    colorblind-safe colors.

-   :material-speedometer:{ .lg .middle } **Grow without rewriting**

    ---

    The same commands work on 34 vertices or 4 million. No cluster, no GPU,
    no new code.

-   :material-shape-plus:{ .lg .middle } **Test your ideas**

    ---

    Generate realistic networks from classic models. The same seed gives the
    same network every time.

-   :material-check-decagram:{ .lg .middle } **Trust the numbers**

    ---

    Core algorithms are checked against NetworkX on every change, and the
    [checks are public](correctness.md).

</div>

## Fits the way you work

<div class="trio" markdown>
<div markdown>
### Ready in a minute
Download one file and run it. No Python environment, no packages, no version conflicts.
</div>
<div markdown>
### Plays well with others
Results come out as tables, CSV or JSON, ready for Python, R, spreadsheets or your pipeline.
</div>
<div markdown>
### Free and open
MIT licensed. Use it in research, in products and at work.
</div>
</div>

## Analyze your first network today

<div class="paths" markdown>
[**Get started** Install it and get your first results in 60 seconds.](getting-started.md)
[**Take the tour** Explore a 100,000-node network step by step.](tutorials/quickstart.md)
[**Read the guide** Learn which analysis answers your question.](userguide/ingest.md)
[**See the gallery** Figures you can make with a single command.](gallery.md)
[**Read a use case** How six fields use it, with the timings.](usecases/index.md)
</div>
