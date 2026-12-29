---
description: "What breaks under attack, and which links are likely to appear next."
---

# Robustness & link prediction

*What happens under attack, and what is likely to appear next?*

## Hub-removal robustness

`robustness` repeatedly removes the highest-degree remaining vertex and
tracks the largest connected component's collapse:

```console
$ bloodgraph robustness karate.bgraph
```

```
removed_pct  lcc_fraction
-----------  --------------------
10           0.5882352941176471
20           0.23529411764705882
30           0.14705882352941177
```

On Karate, removing the top ~10% of degree hubs already destroys 40% of
connectivity, a hallmark of scale-free fragility. Compare against
`generate --model erdos-renyi` on the same n/m: random graphs degrade
smoothly, hubs make real networks brittle.

Companion views of fragility: `articulation` and `bridges` (single-point
failures), `kcore` (layered peeling: who is in the robust core?), and
`rich-club` (do the highest-degree vertices interconnect more than
chance?).

## Link prediction

`link-score` scores **one vertex pair** with all four standard predictors
at once:

```console
$ bloodgraph link-score karate.bgraph --from 0 --to 12
```

```
metric                   value
-----------------------  --------------------
common_neighbors         1
jaccard                  0.058823529411764705
adamic_adar              1.2850972089384687
resource_allocation      0.16666666666666666
preferential_attachment  32.0
```

| Score | Intuition |
|---|---|
| `common_neighbors` | raw shared-friend count |
| `jaccard` | shared neighbors normalized by union |
| `adamic-adar` | shared neighbors weighted down by *their* degree |
| `resource-allocation` | like adamic-adar, harsher on hubs |
| `preferential-attachment` | product of degrees, the pure scale-free prior |

To score *many* pairs, `run` a pipeline or drive the command per pair from
a script; see [Working at scale](scale.md). Missing edges with high
adamic-adar are the classic "should know each other" candidates
(link-prediction folklore: the Karate Club did split, and the missing edges
among 0's and 33's factions are exactly where the future member flows ran).

## Degree heterogeneity

- `powerlaw-fit`: fitted γ, d_min, and a KS statistic so you can judge
  the fit honestly (not every heavy tail is a power law).
- `degree-distribution`: the histogram, and with `--svg` the publication
  figure with log-log CCDF.

```console
$ bloodgraph powerlaw-fit ba.bgraph
```

```
metric   value
-------  -------------------
gamma    3.214536514628204
d_min    2
n_tail   200
ks_stat  0.10454425310513285
```
