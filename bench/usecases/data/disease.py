import gzip, os, collections
E = os.path.expanduser("~/.cache/bgbench/uc/disease/")
S = os.path.expanduser("~/.cache/bgbench/uc/string/")
sym = {}
with gzip.open(E + "Homo_sapiens.gene_info.gz", "rt") as f:
    head = next(f).lstrip("#").split("\t")
    gid, symbol, syn = head.index("GeneID"), head.index("Symbol"), head.index("Synonyms")
    for line in f:
        c = line.split("\t")
        sym[c[gid]] = c[symbol]
known = set()
for line in open(S + "links700.csv"):
    a, b, _ = line.split(",")
    known.add(a); known.add(b)
d = collections.defaultdict(set)
names = {}
with gzip.open(E + "dg.tsv.gz", "rt") as f:
    next(f)
    for line in f:
        c = line.rstrip("\n").split("\t")
        g = sym.get(c[2])
        names[c[0]] = c[1].strip('"')
        if g and g in known:
            d[c[0]].add(g)
big = {k: v for k, v in d.items() if len(v) >= 20}
print("diseases", len(d), "with >=20 genes in the network", len(big),
      "genes", sum(len(v) for v in big.values()))
with open(E + "disease_genes.csv", "w") as f:
    for k, v in sorted(big.items()):
        f.write("%s,%s,%s\n" % (k, names[k].replace(",", " "), " ".join(sorted(v))))
