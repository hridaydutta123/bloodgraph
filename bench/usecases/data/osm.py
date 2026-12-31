# Berlin streets: a road network for cars, junction -> junction, weighted by driving minutes.
import os, osmium, math
start = None
D = os.path.expanduser("~/.cache/bgbench/uc/osm/")
SPEED = {"motorway": 100, "trunk": 80, "primary": 50, "secondary": 50, "tertiary": 50,
         "residential": 30, "unclassified": 30, "living_street": 10, "motorway_link": 60,
         "trunk_link": 50, "primary_link": 40, "secondary_link": 40, "tertiary_link": 40, "service": 20}

class Count(osmium.SimpleHandler):
    def __init__(self):
        super().__init__(); self.seen = {}; self.ways = []
    def way(self, w):
        t = w.tags.get("highway")
        if t not in SPEED or w.tags.get("access") in ("private", "no"): return
        ns = [n.ref for n in w.nodes]
        if len(ns) < 2: return
        for n in ns:
            self.seen[n] = self.seen.get(n, 0) + 1
        try: speed = float(str(w.tags.get("maxspeed", "")).split()[0])
        except Exception: speed = SPEED[t]
        self.ways.append((ns, speed if 5 <= speed <= 140 else SPEED[t],
                          w.tags.get("oneway") in ("yes", "true", "1"),
                          w.tags.get("name") or w.tags.get("ref") or ""))

c = Count(); c.apply_file(D + "berlin.osm.pbf", locations=False)
junction = {n for n, k in c.seen.items() if k > 1}
for ns, _, _, _ in c.ways:
    junction.add(ns[0]); junction.add(ns[-1])
print("ways", len(c.ways), "junctions", len(junction))

loc = {}
class Loc(osmium.SimpleHandler):
    def node(self, n):
        if n.id in junction: loc[n.id] = (n.location.lat, n.location.lon)
Loc().apply_file(D + "berlin.osm.pbf")
print("located", len(loc))

def metres(a, b):
    (la, lo), (lb, lb2) = loc[a], loc[b]
    x = math.radians(lb2 - lo) * math.cos(math.radians((la + lb) / 2))
    y = math.radians(lb - la)
    return 6371000 * math.hypot(x, y)

edges, street = {}, {}
for ns, speed, oneway, name in c.ways:
    prev, dist, start = None, 0.0, None
    for n in ns:
        if n not in loc: continue
        if prev is not None: dist += metres(prev, n)
        if prev is not None and n in junction and start is not None:
            minutes = dist / 1000 / speed * 60
            for a, b in (((start, n),) if oneway else ((start, n), (n, start))):
                key = (a, b)
                if key not in edges or edges[key] > minutes:
                    edges[key] = minutes
                    street[key] = name
            start, dist = n, 0.0
        if prev is None:
            start = n
        prev = n
with open(D + "berlin.csv", "w") as f:
    for (a, b), m in edges.items():
        f.write(f"{a},{b},{m:.5f}\n")
with open(D + "berlin_xy.csv", "w") as f:
    for n in {x for e in edges for x in e}:
        f.write("%d,%.6f,%.6f\n" % (n, loc[n][0], loc[n][1]))
with open(D + "streets.csv", "w") as f:
    for (a, b), name in street.items():
        if name:
            f.write("%d,%d,%s\n" % (a, b, name.replace(",", " ")))
print("edges", len(edges), "named", sum(1 for v in street.values() if v))
