# Turning the published files into networks

Each script here downloads nothing: it reads the file as its publisher ships it, from
`~/.cache/bgbench/uc/<name>/`, and writes the CSV the case study imports. `get.sh` fetches them.

| Script | Published file | What it writes |
|---|---|---|
| `debian.py` | `Packages.xz` from deb.debian.org | `depends.csv`, `breaks.csv` |
| `bio.py` | STRING v12.0 human links and names | `links700.csv` |
| `disease.py` | SNAP DG-AssocMiner, NCBI gene_info | `disease_genes.csv` |
| `osm.py` | a Geofabrik `.osm.pbf` extract | `berlin.csv`, `streets.csv` |
| `retail.py` | UCI Online Retail II | `together.csv`, `products.csv` |
| `wiki.py` | Wikimedia `page`, `pagelinks`, `linktarget`, `redirect` dumps | `links.csv`, `titles.csv` |

The Elliptic case reads its published CSVs directly.
