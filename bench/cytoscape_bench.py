#!/usr/bin/env python3
"""Cytoscape.js cose layout timing on identical BA fixtures (headless chromium).
Writes rows appended to bench/LAYOUT_RESULTS.md."""
import asyncio
import json
import os
import sys
import tempfile

from playwright.async_api import async_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
BG = os.environ.get("BG", os.path.join(HERE, "..", "bloodgraph"))

HTML = """<!doctype html><html><head>
<script src="cytoscape.min.js"></script>
</head><body><div id="cy"></div><script>
var elements = %s;
setTimeout(function(){
  var t0 = performance.now();
  var cy = cytoscape({ container: document.getElementById('cy'), elements: elements,
    layout: { name: 'cose', animate: false, nodeRepulsion: 12000, idealEdgeLength: 60,
              numIter: 60 } });
  var t1 = performance.now();
  document.title = 'DONE:' + (t1 - t0);
}, 50);
</script></body></html>"""

def build(n, m, seed):
    tmp = tempfile.mkdtemp(prefix="bgcy-")
    bgraph = os.path.join(tmp, f"g{n}.bgraph")
    subprocess_run = __import__("subprocess").run
    subprocess_run([BG, "generate", "--model", "barabasi-albert", "--nodes", str(n),
                    "--m", str(m), "--seed", str(seed), "-o", bgraph],
                   check=True, capture_output=True)
    raw = open(bgraph, "rb").read()
    nv = int.from_bytes(raw[8:16], "little")
    off = [int.from_bytes(raw[32+8*i:40+8*i], "little") for i in range(nv+1)]
    tb = 32 + 8*(nv+1)
    els = []
    for v in range(nv):
        els.append({"data": {"id": str(v)}})
    for v in range(nv):
        for i in range(off[v], off[v+1]):
            w = int.from_bytes(raw[tb+4*i:tb+4*i+4], "little")
            if v < w:
                els.append({"data": {"source": str(v), "target": str(w)}})
    return json.dumps(els), nv, len([1 for v in range(nv) for i in range(off[v], off[v+1]) if v < int.from_bytes(raw[tb+4*i:tb+4*i+4], "little")])

async def main():
    rows = []
    async with async_playwright() as p:
        b = await p.chromium.launch(headless=True)
        pg = await b.new_page(viewport={"width": 1200, "height": 900})
        for n in [500, 2000, 5000]:
            els, nv, arcs = build(n, 10, 7)
            html = HTML % els
            d = tempfile.mkdtemp()
            import shutil
            shutil.copy("/tmp/cytoscape.min.js", os.path.join(d, "cytoscape.min.js"))
            path = os.path.join(d, "cy.html")
            open(path, "w").write(html)
            await pg.goto("file://" + path, wait_until="domcontentloaded")
            try:
                await pg.wait_for_function("document.title.startsWith('DONE')", timeout=120000)
                ms = float((await pg.title()).split(":")[1])
                rows.append((nv, arcs, ms / 1000.0))
                print(f"cytoscape n={nv}: {ms/1000:.4f} s")
            except Exception as e:
                print(f"cytoscape n={nv}: TIMEOUT/FAIL", e)
        await b.close()
    with open(os.path.join(HERE, "LAYOUT_RESULTS.md"), "a") as f:
        f.write("## Cytoscape.js cose (headless chromium, animate=false, numIter=60)\n\n")
        for nv, arcs, secs in rows:
            f.write(f"- n={nv} arcs={arcs}: {secs:.4f} s\n")
        f.write("\n")

asyncio.run(main())
