#!/usr/bin/env python3
"""Rewrite the use-case table in README.md from bench/results/usecases.jsonl.

Run it after the measurements change:  python3 scripts/readme_usecases.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import docs_hooks as d  # noqa: E402

README = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "README.md")
SITE = "https://hridaydutta123.github.io/bloodgraph/usecases/"
START, END = "<!-- usecases:start -->", "<!-- usecases:end -->"
# case, page, field, the one task the page is built around
HEADLINE = [
    ("supply-chain", "supply-chain", "Software", "blast-radius-all", "What breaks if this package breaks, for all 59,414"),
    ("disease-genes", "disease-genes", "Biology", "sweep", "Rank candidate genes for 259 diseases"),
    ("fraud-triage", "fraud", "Finance", "triage", "Queue the payments around known criminal ones"),
    ("city-streets", "city-streets", "Cities", "through-traffic", "Find the streets carrying through traffic"),
    ("shop-baskets", "shop", "Retail", "connectors", "Rank the products that connect the catalogue"),
    ("site-links", "site-links", "Web", "pagerank", "Rank every page of a 13-million-link site"),
]


def table():
    rows = ["| Field | The question | BloodGraph | Best of igraph / NetworkX |",
            "|---|---|---:|---:|"]
    for case, page, field, task, question in HEADLINE:
        mine = d.uc_time(case, task, "bloodgraph")
        if not mine or not mine["seconds"]:
            continue
        others = [(d.uc_time(case, task, t), t) for t in ("igraph", "networkx")]
        others = [(r["seconds"], t) for r, t in others if r and r["seconds"]]
        if others:
            best, who = min(others)
            other = f"{d.seconds(best)} <sub>{d.UC_NAME[who]}</sub>"
        else:
            other = "cannot do it"
        rows.append(f"| [{field}]({SITE}{page}/) | {question} | **{d.seconds(mine['seconds'])}** | {other} |")
    return "\n".join(rows)


def main():
    with open(README) as f:
        text = f.read()
    a, b = text.index(START) + len(START), text.index(END)
    new = text[:a] + "\n\n" + table() + "\n\n" + text[b:]
    with open(README, "w") as f:
        f.write(new)
    print(table())


if __name__ == "__main__":
    main()
