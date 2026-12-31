# Debian bookworm package dependency graph: package -> package it needs to run.
import lzma, re, os, sys
src = os.path.expanduser("~/.cache/bgbench/uc/debian/Packages.xz")
out = os.path.expanduser("~/.cache/bgbench/uc/debian/depends.csv")
rev = os.path.expanduser("~/.cache/bgbench/uc/debian/breaks.csv")
provides = {}   # virtual name -> real package
fields = {}
blocks = []
with lzma.open(src, "rt", encoding="utf-8", errors="replace") as f:
    cur = {}
    for line in f:
        if line == "\n":
            if cur: blocks.append(cur)
            cur = {}
        elif line[0] not in " \t":
            k, _, v = line.partition(":")
            cur[k] = v.strip()
            last = k
        else:
            cur[last] = cur.get(last, "") + " " + line.strip()
    if cur: blocks.append(cur)
names = {b["Package"] for b in blocks}
for b in blocks:
    for p in b.get("Provides", "").split(","):
        p = p.strip().split()[0] if p.strip() else ""
        if p and p not in names:
            provides.setdefault(p, b["Package"])
edges = set()
for b in blocks:
    a = b["Package"]
    for key in ("Depends", "Pre-Depends"):
        for group in b.get(key, "").split(","):
            for alt in group.split("|"):
                dep = alt.strip().split()[0].split(":")[0] if alt.strip() else ""
                if not dep: continue
                dep = dep if dep in names else provides.get(dep)
                if dep and dep != a:
                    edges.add((a, dep))
                break   # first alternative is the default choice
with open(out, "w") as f, open(rev, "w") as r:
    for a, b in sorted(edges):
        f.write(f"{a},{b}\n")       # a needs b
    for a, b in sorted((b, a) for a, b in edges):
        r.write(f"{a},{b}\n")       # if a breaks, b breaks
print("packages", len(names), "edges", len(edges))
