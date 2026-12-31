# STRING human protein links (score >= 700, "high confidence") + disease-gene table.
import gzip, os, csv
D = os.path.expanduser("~/.cache/bgbench/uc/string/")
E = os.path.expanduser("~/.cache/bgbench/uc/disease/")
name = {}
with gzip.open(D + "info.txt.gz", "rt") as f:
    next(f)
    for line in f:
        c = line.split("\t")
        name[c[0]] = c[1]
kept = 0
with gzip.open(D + "links.txt.gz", "rt") as f, open(D + "links700.csv", "w") as o, open(D + "links_all.csv", "w") as a:
    next(f)
    for line in f:
        p, q, s = line.split()
        s = int(s)
        a.write(f"{name.get(p,p)},{name.get(q,q)},{s}\n")
        if s >= 700:
            o.write(f"{name.get(p,p)},{name.get(q,q)},{s}\n"); kept += 1
print("proteins", len(name), "links>=700", kept)
# disease -> gene symbols: the file has Entrez gene ids; map through STRING? use a symbol map
