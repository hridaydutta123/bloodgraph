import os, sys
sys.path.insert(0, "/tmp/uc")
from sqldump import rows, unq
D = os.path.expanduser("~/.cache/bgbench/uc/wiki/")
title, redirect_src = {}, set()
for c in rows(D + "page.sql.gz", 12):
    if c[1] == b"0":
        pid = int(c[0]); title[pid] = unq(c[2])
        if c[3] == b"1": redirect_src.add(pid)
by_title = {v: k for k, v in title.items()}
rd = {}
for c in rows(D + "redirect.sql.gz", 5):
    if c[1] == b"0":
        f = int(c[0])
        if f in redirect_src:
            t = by_title.get(unq(c[2]))
            if t is not None: rd[f] = t
lt = {}
for c in rows(D + "linktarget.sql.gz", 3):
    if c[1] == b"0":
        p = by_title.get(unq(c[2]))
        if p is not None: lt[int(c[0])] = p
kept = 0
with open(D + "links.csv", "w") as f:
    for c in rows(D + "pagelinks.sql.gz", 3):
        if c[1] != b"0": continue
        a, b = int(c[0]), lt.get(int(c[2]))
        if b is None: continue
        a, b = rd.get(a, a), rd.get(b, b)
        if a == b or a not in title or b not in title: continue
        f.write(f"{a},{b}\n"); kept += 1
with open(D + "titles.csv", "w") as f:
    for pid, name in title.items():
        if pid not in redirect_src:
            f.write("%d,%s\n" % (pid, name.decode("utf-8", "replace")))
print("articles", len(title) - len(redirect_src), "redirects", len(redirect_src), "links", kept)
