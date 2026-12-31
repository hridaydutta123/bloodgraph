---
description: "A gift shop's two years of orders: product families from what customers buy together, and what to recommend next to a product."
---

# What a shop's customers buy together

!!! quote "The question"

    A merchandiser has two years of orders and no idea how to arrange the catalogue.
    **Which products form a family that belongs on one shelf, or one page?** And when someone
    has a product in their basket, **what should sit under "goes well with this"?**

## The data

[Online Retail II](https://archive.ics.uci.edu/dataset/502/online+retail+ii): every order a UK
gift wholesaler took between 2009 and 2011 — <!-- uc:number shop-baskets orders --> orders. Two
products are linked when an order holds both, and the link counts how many orders did. Pairs
seen fewer than three times are dropped.

<!-- uc:number shop-baskets products --> products, <!-- uc:number shop-baskets pairs --> pairs.

```bash
python3 bench/usecases/data/retail.py        # product,product,orders holding both
bloodgraph import together.csv -o shop.bgraph --weights
```

## Which products form a family?

```bash
bloodgraph communities shop.bgraph --membership
```

<!-- uc:number shop-baskets families --> families, found in
<!-- uc:seconds shop-baskets families -->. The six largest, with their best sellers:

<!-- uc:answer shop-baskets families -->

Lunch bags with lunch bags, jewellery with jewellery, oil burners with candle holders. Nobody
labelled any of this; it comes out of who bought what in the same order.

## What goes with this product?

```python
import bloodgraph as bg

g = bg.read("together.csv", weighted=True)
score = g.pagerank(personalization=["22423"], weighted=True)     # Regency Cakestand 3 Tier
```

<!-- uc:answer shop-baskets recommend -->

The first list is dominated by the shop's best sellers, because they are in every basket. The
second divides by how much each product sells anyway, which is usually the list you want on a
product page.

## Which products hold the catalogue together?

```bash
bloodgraph betweenness shop.bgraph --exact --top 10
```

<!-- uc:answer shop-baskets connectors -->

These are the products that stand on the path between two others: lose them and the catalogue
falls into pieces that no longer share a basket.

## What it cost

<!-- uc:times shop-baskets load families recommend-all connectors -->

## Where igraph does it better

`communities` **ignores link weights**. On this data that costs something real: using the
weights, igraph's Louvain finds a split that scores
<!-- uc:number shop-baskets weighted_modularity_igraph_weighted f --> against BloodGraph's
<!-- uc:number shop-baskets weighted_modularity_bloodgraph f --> on the same measure. Compare
like with like — no weights on either side — and BloodGraph is level with both tools and
faster:

| Split | Modularity, weights ignored | Modularity, weights counted |
|---|---|---|
| BloodGraph `communities` | **<!-- uc:number shop-baskets modularity_bloodgraph f -->** | <!-- uc:number shop-baskets weighted_modularity_bloodgraph f --> |
| igraph, weights ignored | <!-- uc:number shop-baskets modularity_igraph f --> | <!-- uc:number shop-baskets weighted_modularity_igraph f --> |
| NetworkX, weights ignored | <!-- uc:number shop-baskets modularity_networkx f --> | <!-- uc:number shop-baskets weighted_modularity_networkx f --> |
| igraph, using the weights | <!-- uc:number shop-baskets modularity_igraph_weighted f --> | **<!-- uc:number shop-baskets weighted_modularity_igraph_weighted f -->** |

If your weights carry the meaning, use igraph for this one step.

## Checked against the usual tools

<!-- uc:checks shop-baskets -->
