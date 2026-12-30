---
description: "Ready-made network figures for papers and slides, with the code behind each one."
---

# Examples gallery

**From a network file to a figure for your paper, in two lines.** BloodGraph draws 18 kinds of figure
and saves them as PDF or SVG. Both stay sharp at any size, and you need no other package.

```python
import bloodgraph as bg

g = bg.read("lesmis.csv")
g.plot("network", "figure.pdf")
```

Open **Code** under any figure to copy it. To follow along, download the example data:
[Les Misérables](data/lesmis.csv), [karate club](data/karate.csv), [Southern women](data/southern-women.csv),
[network scientists](data/netscience.csv).

<!-- gallery -->

## Put it in a paper

<!-- gallery panel -->

| You want | Use |
|---|---|
| One column of a two-column paper | `width="column"` (3.5 inches) |
| The full page width | `width="page"` (7.2 inches) |
| Another size, in inches | `width=6, height=4` |
| Slides with a dark background | `theme="dark"` |
| A title inside the figure | `title="My network"` |
| Your own scores or groups as colors | `color={vertex: value, ...}` |
| To see it in Jupyter without saving | `g.plot("network")` |

- In directed networks, communities and clustering ignore the direction of links.
- The colors were chosen to stay apart for readers with color blindness. With more than eight
  communities, the small ones share a gray.
- PDF text uses Helvetica without embedding it. If your publisher asks for embedded fonts, save the SVG
  and convert it with Inkscape.
- PDF covers Western European letters. For names in other scripts, use SVG.

## Interactive and other tools

??? note "Explore a network in the browser"

    One HTML file with zoom and pan. It works offline, so you can send it to a colleague.

    ```console
    $ bloodgraph import karate.csv -o karate.bgraph
    $ bloodgraph visualize karate.bgraph -o karate.html
    ```

??? note "Continue in Cytoscape, Gephi or D3"

    Export the network and style it there.

    ```console
    $ bloodgraph export karate.bgraph -o karate.json      # Cytoscape.js, D3
    $ bloodgraph export karate.bgraph -o karate.graphml   # Gephi, Cytoscape
    ```

    ![Karate club in Cytoscape](img/karate_cytoscape.png)

??? note "Figures from the command line"

    ```console
    $ bloodgraph visualize karate.bgraph --svg -o karate.svg
    $ bloodgraph degree-distribution karate.bgraph --svg -o degrees.svg
    $ bloodgraph report karate.bgraph --html -o report.html
    ```

??? note "Data sources"

    - Les Misérables: characters who appear in the same chapter. D. E. Knuth, *The Stanford GraphBase*, 1993.
    - Karate club: W. W. Zachary, *Journal of Anthropological Research*, 1977.
    - Southern women: A. Davis, B. B. Gardner and M. R. Gardner, *Deep South*, 1941.
    - Network scientists: M. E. J. Newman, *Physical Review E* 74, 2006.
    - Amazon products, US patents, LiveJournal: [SNAP](https://snap.stanford.edu/data/).

Layout ideas were inspired by [paper-plot-skills](https://github.com/sjkncs/paper-plot-skills).
