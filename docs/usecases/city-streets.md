---
description: "Berlin's 251,322 junctions: which streets carry the traffic that is only passing through, and how long the drive is from a depot to everywhere."
---

# The streets of a city

!!! quote "The question"

    A planner wants to know **which streets carry traffic that is only passing through** — the
    ones where a closure hurts everybody, not just the people who live there. A delivery firm
    wants the driving time from a depot to every address it serves. Both are the same
    calculation on the same map.

## The data

Berlin from [OpenStreetMap](https://download.geofabrik.de/europe/germany/berlin.html), as
Geofabrik publishes it: every road a car may drive, cut at junctions, weighted by the minutes it
takes at the posted speed. One-way streets stay one-way.

<!-- uc:number city-streets junctions --> junctions, <!-- uc:number city-streets roads -->
stretches of road.

```bash
curl -O https://download.geofabrik.de/europe/germany/berlin-latest.osm.pbf
python3 bench/usecases/data/osm.py     # junction,junction,minutes
bloodgraph import berlin.csv -o berlin.bgraph --directed --weights
```

## Which streets carry the through traffic?

```bash
bloodgraph edge-betweenness berlin.bgraph --samples 100 --top 20
```

<!-- uc:answer city-streets through-traffic -->

![Berlin's streets, with the busiest picked out](../img/usecases/berlin-traffic.png#only-light){ loading=lazy }
![Berlin's streets, with the busiest picked out](../img/usecases/berlin-traffic-dark.png#only-dark){ loading=lazy }

The A 100 city motorway, the Stadtring, the tunnels under Britz and Grenzallee, the
Elsenbrücke. Anyone who drives in Berlin can check this answer against a Monday morning.

## How long is the drive from the depot?

```bash
bloodgraph dijkstra berlin.bgraph --from 2509242379   # the junction by the depot
```

One command gives the driving time from one place to all
<!-- uc:number city-streets junctions --> junctions. Twenty depots take
<!-- uc:seconds city-streets distances-from-one -->.

## Which junctions hold the city together?

```bash
bloodgraph import berlin.csv -o berlin-und.bgraph --simple --unweighted
bloodgraph articulation berlin-und.bgraph
```

<!-- uc:number city-streets cut_junctions --> junctions would leave part of the map
unreachable if they closed — mostly the ends of dead-end streets, which is the sanity check
that the number is real.

## What it cost

<!-- uc:times city-streets load distances-from-one through-traffic cut-junctions -->

The through-traffic estimate is the one that matters here:
<!-- uc:seconds city-streets through-traffic --> against
<!-- uc:seconds city-streets through-traffic networkx --> for NetworkX doing the same amount of
work, which is <!-- uc:speedup city-streets through-traffic networkx --> faster. **igraph
cannot do this task at all**: it has no sampled betweenness, so it would have to start from all
<!-- uc:number city-streets junctions --> junctions.

## Checked against the usual tools

<!-- uc:checks city-streets -->
