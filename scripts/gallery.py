"""The examples gallery: every figure with the code that makes it.

python3 scripts/gallery.py [name ...] draws docs/img/gallery/ with the installed bloodgraph package.
docs_hooks.py puts the same list on the page.
"""
import os
import sys

DOCS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "docs")

LESMIS = 'g = bg.read("lesmis.csv")'
GROUPS = [
    ("Draw the network", "The whole network or one part of it. Up to 5,000 vertices.", [
        ("network", "Communities", "Who belongs together? Color shows the community, size the number of neighbors.", LESMIS,
         'g.plot("network", "{}")'),
        ("network-score", "Colored by a score", "Any measure can set the color and the size. Here: betweenness, the characters who connect others.", LESMIS,
         'g.plot("network", "{}", color="betweenness", size="betweenness")'),
        ("ego", "One vertex and its surroundings", "One ring per hop. Works on networks of any size.", LESMIS,
         'g.plot("ego", "{}", vertex="Cosette")'),
        ("path", "Shortest path", "How are two vertices connected?", LESMIS,
         'g.plot("path", "{}", source="Napoleon", target="Gavroche")'),
        ("circle", "Circle", "Links within and between communities, with every name readable.", LESMIS,
         'g.plot("circle", "{}", labels=True)'),
        ("cores", "k-cores", "The dense core in the middle, the periphery outside.", LESMIS,
         'g.plot("cores", "{}")'),
        ("arc", "Arcs", "All vertices on one line. Good for wide figures and small networks.", 'g = bg.read("karate.csv")',
         'g.plot("arc", "{}")'),
        ("two-sides", "Two-mode network", "People and events, authors and papers, users and items.", 'g = bg.read("southern-women.csv")',
         'g.plot("two_sides", "{}")'),
        ("matrix", "Adjacency matrix", "Communities show as blocks. Clearer than a drawing when links are dense.", LESMIS,
         'g.plot("matrix", "{}")'),
        ("large", "A larger network", "379 scientists who wrote papers together, the largest group in the netscience network.", 'g = bg.read("netscience.csv")',
         'g.plot("network", "{}", labels=0)'),
    ]),
    ("Find who matters", "Rank vertices and compare measures. These charts work on large networks too.", [
        ("ranking", "Ranking", "The top vertices by any measure.", LESMIS, 'g.plot("ranking", "{}", by="pagerank", top=12)'),
        ("compare", "Two measures", "Points above the crowd have few neighbors but connect many others.", LESMIS,
         'g.plot("compare", "{}", x="degree", y="betweenness")'),
        ("profile", "Profile", "Is the leader the same on every measure?", LESMIS, 'g.plot("profile", "{}", top=10)'),
        ("correlation", "Agreement between measures", "Which measures say the same thing, and which add something new.", LESMIS,
         'g.plot("correlation", "{}")'),
    ]),
    ("Describe the whole network", "The standard charts of a network paper. These work on networks with millions of vertices.", [
        ("degrees", "Degree distribution", "On log scales, with a power-law fit. Here: 262,111 Amazon products.", 'g = bg.read("amazon0302.txt")',
         'g.plot("degrees", "{}")'),
        ("degree-distributions", "Several networks in one chart", "Compare your networks with each other, or data with a model.",
         'graphs = {"Amazon products": bg.read("amazon0302.txt"), "US patents": bg.read("cit-Patents.txt"),\n'
         '          "LiveJournal": bg.read("soc-LiveJournal1.txt")}',
         'bg.figures.degree_distributions(graphs, "{}")'),
        ("robustness", "Robustness", "Does the network fall apart when vertices disappear, at random or on purpose?", LESMIS, 'g.plot("robustness", "{}")'),
        ("distances", "Distances", "How many steps separate two vertices?", 'g = bg.read("netscience.csv")', 'g.plot("distances", "{}")'),
        ("communities", "Community sizes", "With the number of communities and the modularity.", 'g = bg.read("netscience.csv")', 'g.plot("communities", "{}")'),
        ("mixing", "Links between communities", "How closed is each community?", LESMIS, 'g.plot("mixing", "{}")'),
        ("clustering", "Clustering by degree", "A falling line points to a hierarchy: small tight groups joined by hubs.", 'g = bg.read("amazon0302.txt")',
         'g.plot("clustering", "{}")'),
    ]),
]
PANEL = '''g = bg.read("lesmis.csv")
bg.figures.panel([
    g.plot("network", width="column", labels=5),
    g.plot("ranking", width="column", by="betweenness", top=11),
    g.plot("degrees", width="column"),
    g.plot("robustness", width="column"),
], "{}")'''


def main(only):
    import bloodgraph as bg
    import bloodgraph.figures
    out, data = os.path.join(DOCS, "img", "gallery"), os.path.join(DOCS, "data")
    big = os.path.expanduser(os.environ.get("BIG", "~/.cache/bgbench/nvidia"))
    files = {"amazon0302.txt": "amazon0302.u.bgraph", "cit-Patents.txt": "citpatents.u.bgraph", "soc-LiveJournal1.txt": "livejournal.u.bgraph"}
    os.makedirs(out, exist_ok=True)

    class Bg:
        figures = bg.figures

        @staticmethod
        def read(name, **_):  # the big networks come from a local cache
            return bg.read(os.path.join(big, files[name]) if name in files else os.path.join(data, name))

    items = [(name, load + "\n" + draw) for _, _, group in GROUPS for name, _, _, load, draw in group] + [("panel", PANEL)]
    for name, code in items:
        if only and name not in only:
            continue
        for theme, end in (("light", ".svg"), ("light", ".pdf"), ("dark", "-dark.svg")):
            run = code.replace("{}", os.path.join(out, name + end))
            if theme == "dark":
                run = run.replace('-dark.svg"', '-dark.svg", theme="dark"') if name != "panel" else run.replace('width="column"', 'width="column", theme="dark"')
            exec(run, {"bg": Bg})
        print(name, *(os.path.getsize(os.path.join(out, name + e)) for e in (".svg", ".pdf")))


if __name__ == "__main__":
    main(sys.argv[1:])
